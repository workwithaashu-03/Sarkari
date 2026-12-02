# agent/Exam_Engine/simulation_service.py
# Real Exam Simulation Mode — Whole paper attempt, answer buffer, negative marking, report card.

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
    ExamStartRequest,
    ExamSessionStartResponse,
    ExamSaveAnswerRequest,
    ExamSubmitRequest,
    ExamReportCard,
    SubjectScoreBreakdown,
    QuestionEvaluationDetail,
)
from agent.Question_Generator_Agent.agent import get_generator_graph

IST = timezone(timedelta(hours=5, minutes=30))

class ExamSimulationService:
    """Handles real exam simulation logic (Batch Mode)."""

    @staticmethod
    async def start_exam(request: ExamStartRequest) -> ExamSessionStartResponse:
        """
        Initializes an exam simulation session.
        Generates full question set via LangGraph, stores answers buffer, and returns safe public questions.
        """
        bp = get_blueprint(request.exam_id)
        if not bp:
            raise ValueError(f"Blueprint for exam '{request.exam_id}' not found.")

        session_id = f"sim_{uuid.uuid4().hex[:12]}"
        now_iso = datetime.now(IST).isoformat()

        # Run question generation via LangGraph
        graph = get_generator_graph()
        initial_state = {
            "exam_id": request.exam_id,
            "mode": "custom" if request.custom_question_count else "official",
            "language": request.language,
            "difficulty": request.difficulty,
            "total_questions": request.custom_question_count or bp.total_questions,
            "chunk_size": 5,
            "subject_overrides": None,
            "request_id": session_id,
            "custom_topics": request.custom_topics,
            "custom_topics_text": request.custom_topics_text,
            "grounding_notes": getattr(request, "grounding_notes", None),
            "chunk_tasks": [],
            "worker_outputs": [],
            "final_questions": [],
            "total_generated": 0,
            "tokens_used": {},
            "error": None
        }

        # Invoke graph
        result = await graph.ainvoke(initial_state, config={"configurable": {"thread_id": session_id}})
        generated_questions: List[MCQQuestion] = result.get("final_questions", [])

        # Total marks & time limits
        total_q = len(generated_questions)
        marks_per_q = bp.rules.marks_per_correct
        total_marks = total_q * marks_per_q
        
        # Duration: standard proportional time
        duration_minutes = bp.rules.duration_minutes
        if request.custom_question_count:
            duration_minutes = max(5, int((request.custom_question_count / bp.total_questions) * bp.rules.duration_minutes))
        time_limit_sec = duration_minutes * 60

        # Build public safe question list (no correct answers, no explanations)
        public_questions: List[PublicQuestion] = []
        for q in generated_questions:
            public_questions.append(
                PublicQuestion(
                    id=q.id,
                    exam_id=q.exam_id,
                    subject=q.subject,
                    topic=q.topic,
                    difficulty=q.difficulty,
                    language=q.language,
                    marks=q.marks,
                    negative_marks=q.negative_marks,
                    question_text=q.question_text,
                    options=q.options,
                )
            )

        # Store session in SQLite
        questions_dict_list = [q.model_dump() for q in generated_questions]
        empty_answers = {}

        async with get_db_connection() as db:
            await db.execute("""
                INSERT INTO exam_sessions (
                    session_id, user_id, exam_id, mode, language, status,
                    total_questions, total_marks, time_limit_seconds, started_at,
                    questions_json, answers_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                session_id, request.user_id, request.exam_id, "simulation",
                request.language, "in_progress", total_q, total_marks,
                time_limit_sec, now_iso, json.dumps(questions_dict_list, ensure_ascii=False),
                json.dumps(empty_answers)
            ))
            await db.commit()

        logger.info(f"[Simulation] Started exam session {session_id} for user {request.user_id} with {total_q} Qs.")

        return ExamSessionStartResponse(
            session_id=session_id,
            user_id=request.user_id,
            exam_id=request.exam_id,
            title=bp.title,
            total_questions=total_q,
            total_marks=total_marks,
            duration_minutes=duration_minutes,
            time_limit_seconds=time_limit_sec,
            negative_marking=bp.rules.negative_marking,
            started_at=now_iso,
            questions=public_questions
        )

    @staticmethod
    async def save_answer(request: ExamSaveAnswerRequest) -> Dict[str, Any]:
        """Progressively auto-saves a candidate's answer during the active exam attempt."""
        async with get_db_connection() as db:
            cursor = await db.execute("SELECT status, answers_json FROM exam_sessions WHERE session_id = ?", (request.session_id,))
            row = await cursor.fetchone()
            if not row:
                raise ValueError("Session not found.")
            if row["status"] != "in_progress":
                raise ValueError(f"Session is {row['status']}, cannot accept answer.")

            current_answers = json.loads(row["answers_json"]) if row["answers_json"] else {}
            current_answers[request.question_id] = {
                "selected_option": request.selected_option_id,
                "time_spent_seconds": request.time_spent_seconds,
                "is_marked_for_review": request.is_marked_for_review,
                "saved_at": datetime.now(IST).isoformat()
            }
            if request.remaining_seconds is not None or request.current_index is not None:
                meta = current_answers.get("__meta__", {})
                if request.remaining_seconds is not None:
                    meta["remaining_seconds"] = max(0, int(request.remaining_seconds))
                if request.current_index is not None:
                    meta["current_index"] = max(0, int(request.current_index))
                meta["updated_at"] = datetime.now(IST).isoformat()
                current_answers["__meta__"] = meta

            await db.execute(
                "UPDATE exam_sessions SET answers_json = ? WHERE session_id = ?",
                (json.dumps(current_answers, ensure_ascii=False), request.session_id)
            )
            await db.commit()

        return {"status": "saved", "question_id": request.question_id, "session_id": request.session_id}

    @staticmethod
    async def pause_session(session_id: str, remaining_seconds: int, current_index: int = 0) -> Dict[str, Any]:
        """Persists remaining timer and current question index so an in-progress exam can be resumed safely."""
        async with get_db_connection() as db:
            cursor = await db.execute("SELECT status, answers_json FROM exam_sessions WHERE session_id = ?", (session_id,))
            row = await cursor.fetchone()
            if not row:
                raise ValueError("Session not found.")
            if row["status"] != "in_progress":
                return {"status": row["status"], "session_id": session_id}

            current_answers = json.loads(row["answers_json"]) if row["answers_json"] else {}
            current_answers["__meta__"] = {
                "remaining_seconds": max(30, int(remaining_seconds)),
                "current_index": max(0, int(current_index)),
                "paused_at": datetime.now(IST).isoformat(),
            }
            await db.execute(
                "UPDATE exam_sessions SET answers_json = ? WHERE session_id = ?",
                (json.dumps(current_answers, ensure_ascii=False), session_id)
            )
            await db.commit()

        return {"status": "paused", "session_id": session_id, "remaining_seconds": max(30, int(remaining_seconds))}

    @staticmethod
    async def get_session_for_resume(session_id: str) -> Dict[str, Any]:
        """Restores an in-progress simulation exam (or returns report if already submitted)."""
        async with get_db_connection() as db:
            cursor = await db.execute("""
                SELECT session_id, user_id, exam_id, language, status, total_questions,
                       total_marks, time_limit_seconds, started_at, questions_json,
                       answers_json, score_summary_json
                FROM exam_sessions WHERE session_id = ?
            """, (session_id,))
            row = await cursor.fetchone()
            if not row:
                raise ValueError("Session not found.")

            if row["status"] == "submitted":
                report = json.loads(row["score_summary_json"]) if row["score_summary_json"] else None
                return {"status": "submitted", "session_id": session_id, "exam_id": row["exam_id"], "report": report}

            bp = get_blueprint(row["exam_id"])
            title = bp.title if bp else row["exam_id"].replace("_", " ").title()
            neg_marking = bp.rules.negative_marking if bp else 0.33

            raw_questions = json.loads(row["questions_json"])
            questions = [MCQQuestion.model_validate(q) for q in raw_questions]
            public_questions = [
                PublicQuestion(
                    id=q.id,
                    exam_id=q.exam_id,
                    subject=q.subject,
                    topic=q.topic,
                    difficulty=q.difficulty,
                    language=q.language,
                    marks=q.marks,
                    negative_marks=q.negative_marks,
                    question_text=q.question_text,
                    options=q.options,
                ).model_dump()
                for q in questions
            ]

            raw_answers = json.loads(row["answers_json"]) if row["answers_json"] else {}
            meta = raw_answers.get("__meta__", {})
            answers_map: Dict[str, str] = {}
            marked_map: Dict[str, bool] = {}
            time_spent_map: Dict[str, int] = {}

            for q_id, entry in raw_answers.items():
                if q_id == "__meta__":
                    continue
                if isinstance(entry, dict):
                    if entry.get("selected_option"):
                        answers_map[q_id] = entry["selected_option"]
                    if entry.get("is_marked_for_review"):
                        marked_map[q_id] = True
                    if entry.get("time_spent_seconds"):
                        time_spent_map[q_id] = int(entry["time_spent_seconds"])
                elif isinstance(entry, str):
                    answers_map[q_id] = entry

            time_limit_sec = int(row["time_limit_seconds"] or 3600)
            if isinstance(meta, dict) and meta.get("remaining_seconds") is not None:
                remaining_sec = max(30, min(time_limit_sec, int(meta["remaining_seconds"])))
            else:
                remaining_sec = time_limit_sec

            current_index = 0
            if isinstance(meta, dict) and meta.get("current_index") is not None:
                current_index = max(0, min(len(public_questions) - 1, int(meta["current_index"]))) if public_questions else 0

            return {
                "status": "in_progress",
                "session_id": row["session_id"],
                "user_id": row["user_id"],
                "exam_id": row["exam_id"],
                "title": title,
                "total_questions": len(public_questions),
                "total_marks": float(row["total_marks"]),
                "time_limit_seconds": time_limit_sec,
                "remaining_seconds": remaining_sec,
                "negative_marking": neg_marking,
                "started_at": row["started_at"],
                "current_index": current_index,
                "answers": answers_map,
                "marked": marked_map,
                "time_spent": time_spent_map,
                "questions": public_questions,
            }

    @staticmethod
    async def submit_exam(request: ExamSubmitRequest) -> ExamReportCard:
        """
        Final paper grading & report generation.
        Calculates exam-accurate negative marking and compiles subject-wise breakdown.
        Zero LLM calls required — uses pre-generated explanations!
        """
        async with get_db_connection() as db:
            cursor = await db.execute("""
                SELECT session_id, user_id, exam_id, language, status, total_questions,
                       total_marks, time_limit_seconds, started_at, questions_json, answers_json, score_summary_json
                FROM exam_sessions WHERE session_id = ?
            """, (request.session_id,))
            row = await cursor.fetchone()
            if not row:
                raise ValueError("Session not found.")

            # Idempotency guard: prevent duplicate re-evaluation or score corruption
            if row["status"] == "submitted":
                if row["score_summary_json"]:
                    logger.info(f"[Simulation] Exam {request.session_id} was already submitted. Returning saved report.")
                    return ExamReportCard.model_validate(json.loads(row["score_summary_json"]))
                raise ValueError("This exam session has already been submitted.")

            bp = get_blueprint(row["exam_id"])
            if not bp:
                raise ValueError(f"Blueprint for exam '{row['exam_id']}' not found.")

            raw_questions = json.loads(row["questions_json"])
            questions = [MCQQuestion.model_validate(q) for q in raw_questions]
            
            # Combine saved answers with any batch answers passed at submit time
            answers_data = json.loads(row["answers_json"]) if row["answers_json"] else {}
            if request.answers:
                for q_id, opt in request.answers.items():
                    if q_id not in answers_data:
                        answers_data[q_id] = {"selected_option": opt}
                    else:
                        answers_data[q_id]["selected_option"] = opt

            now_dt = datetime.now(IST)
            now_iso = now_dt.isoformat()
            try:
                started_dt = datetime.fromisoformat(row["started_at"])
                if started_dt.tzinfo is None:
                    started_dt = started_dt.replace(tzinfo=IST)
                duration_sec = max(0, int((now_dt - started_dt).total_seconds()))
            except Exception:
                duration_sec = 0

            # Grading calculations
            negative_marking_rate = bp.rules.negative_marking
            correct_count = 0
            wrong_count = 0
            unattempted_count = 0
            total_obtained_marks = 0.0

            subject_stats: Dict[str, Dict[str, Any]] = {}
            question_evaluations: List[QuestionEvaluationDetail] = []

            for q in questions:
                # Subject bucket
                subj = q.subject
                if subj not in subject_stats:
                    subject_stats[subj] = {
                        "total": 0, "attempted": 0, "correct": 0, "wrong": 0,
                        "unattempted": 0, "marks_obtained": 0.0, "total_marks": 0.0
                    }

                subject_stats[subj]["total"] += 1
                subject_stats[subj]["total_marks"] += q.marks

                user_ans_entry = answers_data.get(q.id)
                selected_opt = None
                if isinstance(user_ans_entry, dict):
                    selected_opt = user_ans_entry.get("selected_option")
                elif isinstance(user_ans_entry, str):
                    selected_opt = user_ans_entry

                is_attempted = bool(selected_opt and selected_opt.strip())
                is_correct = False
                marks_awarded = 0.0

                if not is_attempted:
                    unattempted_count += 1
                    subject_stats[subj]["unattempted"] += 1
                    marks_awarded = 0.0
                elif selected_opt.upper() == q.correct_option_id.upper():
                    is_correct = True
                    correct_count += 1
                    subject_stats[subj]["attempted"] += 1
                    subject_stats[subj]["correct"] += 1
                    marks_awarded = q.marks
                    total_obtained_marks += marks_awarded
                    subject_stats[subj]["marks_obtained"] += marks_awarded
                else:
                    is_correct = False
                    wrong_count += 1
                    subject_stats[subj]["attempted"] += 1
                    subject_stats[subj]["wrong"] += 1
                    # Exam-accurate negative marking deduction
                    marks_awarded = -1.0 * (q.negative_marks if q.negative_marks > 0 else negative_marking_rate)
                    total_obtained_marks += marks_awarded
                    subject_stats[subj]["marks_obtained"] += marks_awarded

                question_evaluations.append(
                    QuestionEvaluationDetail(
                        question_id=q.id,
                        subject=q.subject,
                        topic=q.topic,
                        question_text=q.question_text,
                        options=q.options,
                        selected_option_id=selected_opt,
                        correct_option_id=q.correct_option_id,
                        is_correct=is_correct,
                        is_attempted=is_attempted,
                        marks_awarded=round(marks_awarded, 2),
                        explanation=q.explanation,
                    )
                )

            # Round total score
            total_obtained_marks = round(max(0.0, total_obtained_marks), 2)
            total_marks = float(row["total_marks"])
            percentage = round((total_obtained_marks / total_marks) * 100, 2) if total_marks > 0 else 0.0
            
            attempted_count = correct_count + wrong_count
            accuracy = round((correct_count / attempted_count) * 100, 2) if attempted_count > 0 else 0.0

            # Compile subject breakdown
            breakdowns: List[SubjectScoreBreakdown] = []
            for s_name, stats in subject_stats.items():
                s_att = stats["attempted"]
                s_acc = round((stats["correct"] / s_att) * 100, 2) if s_att > 0 else 0.0
                breakdowns.append(
                    SubjectScoreBreakdown(
                        subject=s_name,
                        total_questions=stats["total"],
                        attempted=stats["attempted"],
                        correct=stats["correct"],
                        wrong=stats["wrong"],
                        unattempted=stats["unattempted"],
                        marks_obtained=round(stats["marks_obtained"], 2),
                        total_marks=round(stats["total_marks"], 2),
                        accuracy_percentage=s_acc
                    )
                )

            report = ExamReportCard(
                session_id=request.session_id,
                user_id=row["user_id"],
                exam_id=row["exam_id"],
                title=bp.title,
                status="submitted",
                total_questions=len(questions),
                attempted_count=attempted_count,
                correct_count=correct_count,
                wrong_count=wrong_count,
                unattempted_count=unattempted_count,
                total_marks=total_marks,
                marks_obtained=total_obtained_marks,
                percentage=percentage,
                accuracy_percentage=accuracy,
                duration_seconds=duration_sec,
                negative_marking_rule=negative_marking_rate,
                subject_breakdown=breakdowns,
                questions_evaluation=question_evaluations
            )

            # Persist submission report in database
            await db.execute("""
                UPDATE exam_sessions
                SET status = 'submitted', submitted_at = ?, duration_seconds = ?,
                    score_summary_json = ?
                WHERE session_id = ?
            """, (now_iso, duration_sec, json.dumps(report.model_dump(), ensure_ascii=False), request.session_id))
            await db.commit()

        # Query tokens consumed for this session
        try:
            token_stats = await get_token_summary(request.session_id)
            total_prompt = sum(b.get("prompt_tokens", 0) for b in token_stats.get("breakdown", []))
            total_comp = sum(b.get("completion_tokens", 0) for b in token_stats.get("breakdown", []))
            call_count = sum(b.get("call_count", 0) for b in token_stats.get("breakdown", []))
            log_session_token_summary(
                session_id=request.session_id,
                session_type="Exam Simulation",
                model_name=GEMINI_MODEL,
                grand_total_tokens=token_stats.get("grand_total_tokens", 0),
                prompt_tokens=total_prompt,
                completion_tokens=total_comp,
                call_count=call_count or 1
            )
        except Exception as e:
            logger.error(f"Error computing session token summary: {e}")

        logger.info(f"[Simulation] Exam {request.session_id} submitted! Score: {total_obtained_marks}/{total_marks} ({accuracy}% accuracy).")
        return report

    @staticmethod
    async def get_report(session_id: str) -> Optional[ExamReportCard]:
        """Retrieves report card for an already submitted exam session."""
        async with get_db_connection() as db:
            cursor = await db.execute("SELECT score_summary_json FROM exam_sessions WHERE session_id = ?", (session_id,))
            row = await cursor.fetchone()
            if not row or not row["score_summary_json"]:
                return None
            return ExamReportCard.model_validate(json.loads(row["score_summary_json"]))

simulation_service = ExamSimulationService()
