# agent/Exam_Engine/practice_service.py
# Drill / Practice Mode — Per-question immediate feedback, streak tracking, zero-LLM instant grading.

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, List, Optional

from config.database import get_db_connection
from config.logger import logger, log_session_token_summary
from config.token_tracker import get_token_summary
from config.blueprint_store import get_blueprint
from constants import GEMINI_MODEL
from model.question_schema import (
    MCQQuestion,
    PublicQuestion,
    PracticeStartRequest,
    PracticeSessionStartResponse,
    PracticeAnswerRequest,
    PracticeAnswerResponse,
    PracticeEndResponse,
)
from agent.Question_Generator_Agent.agent import get_generator_graph

IST = timezone(timedelta(hours=5, minutes=30))

class PracticeDrillService:
    """Handles Drill / Practice Mode with instant per-question feedback."""

    @staticmethod
    async def start_practice(request: PracticeStartRequest) -> PracticeSessionStartResponse:
        """
        Initializes a focused practice drill session.
        Generates practice questions for the specified topic/subject and returns the first question.
        """
        bp = get_blueprint(request.exam_id)
        if not bp:
            raise ValueError(f"Blueprint for exam '{request.exam_id}' not found.")

        session_id = f"prac_{uuid.uuid4().hex[:12]}"
        now_iso = datetime.now(IST).isoformat()

        # Run question generation via LangGraph
        graph = get_generator_graph()
        initial_state = {
            "exam_id": request.exam_id,
            "mode": "custom",
            "language": request.language,
            "difficulty": request.difficulty,
            "total_questions": request.question_count,
            "chunk_size": 5,
            "subject_overrides": {request.subject: request.question_count},
            "request_id": session_id,
            "custom_topics": request.custom_topics,
            "custom_topics_text": request.custom_topics_text or request.topic,
            "grounding_notes": getattr(request, "grounding_notes", None),
            "chunk_tasks": [],
            "worker_outputs": [],
            "final_questions": [],
            "total_generated": 0,
            "tokens_used": {},
            "error": None
        }

        result = await graph.ainvoke(initial_state, config={"configurable": {"thread_id": session_id}})
        questions: List[MCQQuestion] = result.get("final_questions", [])

        if not questions:
            raise RuntimeError("Could not generate practice questions for the requested topic.")

        # First question public view
        first_q = questions[0]
        first_public = PublicQuestion(
            id=first_q.id,
            exam_id=first_q.exam_id,
            subject=first_q.subject,
            topic=first_q.topic,
            difficulty=first_q.difficulty,
            language=first_q.language,
            marks=first_q.marks,
            negative_marks=first_q.negative_marks,
            question_text=first_q.question_text,
            options=first_q.options,
        )

        questions_dict_list = [q.model_dump() for q in questions]

        async with get_db_connection() as db:
            await db.execute("""
                INSERT INTO practice_sessions (
                    session_id, user_id, exam_id, subject, topic, difficulty,
                    language, status, current_index, total_questions, correct_count,
                    wrong_count, unattempted_count, current_score, streak, max_streak,
                    questions_json, answers_history_json, started_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                session_id, request.user_id, request.exam_id, request.subject,
                request.topic or "", request.difficulty, request.language,
                "in_progress", 0, len(questions), 0, 0, 0, 0.0, 0, 0,
                json.dumps(questions_dict_list, ensure_ascii=False),
                json.dumps([]), now_iso, now_iso
            ))
            await db.commit()

        logger.info(f"[Practice] Started practice drill {session_id} for user {request.user_id} ({len(questions)} Qs).")

        return PracticeSessionStartResponse(
            session_id=session_id,
            user_id=request.user_id,
            exam_id=request.exam_id,
            subject=request.subject,
            topic=request.topic,
            difficulty=request.difficulty,
            language=request.language,
            total_questions=len(questions),
            current_index=0,
            first_question=first_public
        )

    @staticmethod
    async def submit_answer(request: PracticeAnswerRequest) -> PracticeAnswerResponse:
        """
        Instant evaluation of a single practice question.
        Compares user's option against pre-generated answer in < 10ms with ZERO LLM calls.
        Delivers pre-generated explanation and serves the next question.
        """
        now_iso = datetime.now(IST).isoformat()

        async with get_db_connection() as db:
            cursor = await db.execute("""
                SELECT session_id, user_id, current_index, total_questions,
                       correct_count, wrong_count, current_score, streak, max_streak,
                       questions_json, answers_history_json, status
                FROM practice_sessions WHERE session_id = ?
            """, (request.session_id,))
            row = await cursor.fetchone()
            if not row:
                raise ValueError("Practice session not found.")
            if row["status"] != "in_progress":
                raise ValueError(f"Session is already {row['status']}.")

            raw_questions = json.loads(row["questions_json"])
            questions = [MCQQuestion.model_validate(q) for q in raw_questions]
            history = json.loads(row["answers_history_json"])

            # Locate question
            current_idx = row["current_index"]
            target_question: Optional[MCQQuestion] = None

            for idx, q in enumerate(questions):
                if q.id == request.question_id:
                    target_question = q
                    break

            if not target_question:
                target_question = questions[min(current_idx, len(questions) - 1)]

            # Grade instantly
            is_correct = (request.selected_option_id.upper() == target_question.correct_option_id.upper())
            
            correct_cnt = row["correct_count"] + (1 if is_correct else 0)
            wrong_cnt = row["wrong_count"] + (0 if is_correct else 1)
            total_att = correct_cnt + wrong_cnt
            
            streak = (row["streak"] + 1) if is_correct else 0
            max_streak = max(row["max_streak"], streak)
            
            marks_gained = target_question.marks if is_correct else 0.0
            new_score = round(row["current_score"] + marks_gained, 2)
            accuracy = round((correct_cnt / total_att) * 100, 2) if total_att > 0 else 0.0

            # Record answer in history
            history.append({
                "question_id": target_question.id,
                "selected_option_id": request.selected_option_id,
                "correct_option_id": target_question.correct_option_id,
                "is_correct": is_correct,
                "time_spent_seconds": request.time_spent_seconds or 0,
                "answered_at": now_iso
            })

            # Next question resolution
            next_idx = current_idx + 1
            is_completed = (next_idx >= len(questions))
            new_status = "completed" if is_completed else "in_progress"
            
            next_public: Optional[PublicQuestion] = None
            if not is_completed:
                nq = questions[next_idx]
                next_public = PublicQuestion(
                    id=nq.id,
                    exam_id=nq.exam_id,
                    subject=nq.subject,
                    topic=nq.topic,
                    difficulty=nq.difficulty,
                    language=nq.language,
                    marks=nq.marks,
                    negative_marks=nq.negative_marks,
                    question_text=nq.question_text,
                    options=nq.options,
                )

            # Update session state in DB
            await db.execute("""
                UPDATE practice_sessions
                SET current_index = ?, correct_count = ?, wrong_count = ?,
                    current_score = ?, streak = ?, max_streak = ?,
                    status = ?, answers_history_json = ?, updated_at = ?
                WHERE session_id = ?
            """, (
                next_idx, correct_cnt, wrong_cnt, new_score, streak, max_streak,
                new_status, json.dumps(history, ensure_ascii=False), now_iso,
                request.session_id
            ))
            await db.commit()

        logger.info(f"[Practice] Question {target_question.id} answered: {'CORRECT' if is_correct else 'WRONG'} (streak={streak}, score={new_score}).")

        return PracticeAnswerResponse(
            session_id=request.session_id,
            question_id=target_question.id,
            is_correct=is_correct,
            selected_option_id=request.selected_option_id,
            correct_option_id=target_question.correct_option_id,
            explanation=target_question.explanation,
            running_score=new_score,
            current_streak=streak,
            total_attempted=total_att,
            correct_count=correct_cnt,
            wrong_count=wrong_cnt,
            accuracy_percentage=accuracy,
            next_question=next_public,
            is_session_completed=is_completed
        )

    @staticmethod
    async def end_practice(session_id: str) -> PracticeEndResponse:
        """Ends drill session and returns overall stats."""
        async with get_db_connection() as db:
            cursor = await db.execute("""
                SELECT session_id, user_id, exam_id, subject, topic, total_questions,
                       correct_count, wrong_count, current_score, max_streak
                FROM practice_sessions WHERE session_id = ?
            """, (session_id,))
            row = await cursor.fetchone()
            if not row:
                raise ValueError("Session not found.")

            total_att = row["correct_count"] + row["wrong_count"]
            acc = round((row["correct_count"] / total_att) * 100, 2) if total_att > 0 else 0.0

            await db.execute("UPDATE practice_sessions SET status = 'completed' WHERE session_id = ?", (session_id,))
            await db.commit()

            # Query tokens consumed for this practice drill
            try:
                token_stats = await get_token_summary(session_id)
                total_prompt = sum(b.get("prompt_tokens", 0) for b in token_stats.get("breakdown", []))
                total_comp = sum(b.get("completion_tokens", 0) for b in token_stats.get("breakdown", []))
                call_count = sum(b.get("call_count", 0) for b in token_stats.get("breakdown", []))
                log_session_token_summary(
                    session_id=session_id,
                    session_type="Practice Drill",
                    model_name=GEMINI_MODEL,
                    grand_total_tokens=token_stats.get("grand_total_tokens", 0),
                    prompt_tokens=total_prompt,
                    completion_tokens=total_comp,
                    call_count=call_count or 1
                )
            except Exception as e:
                logger.error(f"Error computing practice token summary: {e}")

            return PracticeEndResponse(
                session_id=row["session_id"],
                user_id=row["user_id"],
                exam_id=row["exam_id"],
                subject=row["subject"],
                topic=row["topic"],
                total_questions=row["total_questions"],
                attempted_count=total_att,
                correct_count=row["correct_count"],
                wrong_count=row["wrong_count"],
                accuracy_percentage=acc,
                final_score=row["current_score"],
                max_streak=row["max_streak"]
            )

    @staticmethod
    async def get_session_for_resume(session_id: str) -> Dict[str, Any]:
        """Restores an in-progress practice drill session from the database."""
        async with get_db_connection() as db:
            cursor = await db.execute("""
                SELECT session_id, user_id, exam_id, subject, topic, difficulty, language,
                       status, current_index, total_questions, correct_count, wrong_count,
                       current_score, streak, max_streak, questions_json
                FROM practice_sessions WHERE session_id = ?
            """, (session_id,))
            row = await cursor.fetchone()
            if not row:
                raise ValueError("Practice session not found.")

            if row["status"] == "completed":
                summary = await PracticeDrillService.end_practice(session_id)
                return {"status": "completed", "session_id": session_id, "exam_id": row["exam_id"], "summary": summary.model_dump()}

            raw_questions = json.loads(row["questions_json"])
            questions = [MCQQuestion.model_validate(q) for q in raw_questions]
            if not questions:
                raise ValueError("No questions found in this practice session.")

            idx = max(0, min(len(questions) - 1, int(row["current_index"] or 0)))
            cur_q = questions[idx]
            cur_public = PublicQuestion(
                id=cur_q.id,
                exam_id=cur_q.exam_id,
                subject=cur_q.subject,
                topic=cur_q.topic,
                difficulty=cur_q.difficulty,
                language=cur_q.language,
                marks=cur_q.marks,
                negative_marks=cur_q.negative_marks,
                question_text=cur_q.question_text,
                options=cur_q.options,
            ).model_dump()

            return {
                "status": "in_progress",
                "session_id": row["session_id"],
                "user_id": row["user_id"],
                "exam_id": row["exam_id"],
                "subject": row["subject"],
                "topic": row["topic"],
                "difficulty": row["difficulty"],
                "language": row["language"],
                "total_questions": len(questions),
                "current_index": idx,
                "current_question": cur_public,
                "stats": {
                    "correct": row["correct_count"],
                    "wrong": row["wrong_count"],
                    "streak": row["streak"],
                    "maxStreak": row["max_streak"],
                    "score": row["current_score"],
                },
            }

practice_service = PracticeDrillService()
