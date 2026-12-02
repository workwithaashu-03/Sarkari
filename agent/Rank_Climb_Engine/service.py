# agent/Rank_Climb_Engine/service.py
# Sarkari Safar Rank Climb gamification service engine.

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, List, Optional, Tuple

from config.database import get_db_connection
from config.logger import logger
from config.blueprint_store import get_blueprint
from model.question_schema import MCQQuestion, PublicQuestion
from model.rank_climb_schema import (
    RankTier,
    UserXPProfile,
    RankClimbStartRequest,
    RankClimbStartResponse,
    RankClimbAnswerRequest,
    RankClimbAnswerResponse,
    RankClimbEndResponse,
    LeaderboardEntry,
    RankClimbLeaderboardResponse,
)
from agent.Question_Generator_Agent.agent import get_generator_graph

IST = timezone(timedelta(hours=5, minutes=30))

# 8-Tier Sarkari Rank Hierarchy based on Gujarat Government cadre progression
SARKARI_RANKS: List[Dict[str, Any]] = [
    {
        "index": 0,
        "name": "Talati-cum-Mantri",
        "name_gu": "તલાટી-કમ-મંત્રી",
        "xp_required": 0,
        "badge": "🌱",
        "description": "Panchayat executive and village administrative secretary"
    },
    {
        "index": 1,
        "name": "Junior Clerk",
        "name_gu": "જુનિયર ક્લાર્ક",
        "xp_required": 150,
        "badge": "📜",
        "description": "District administrative support & documentation assistant"
    },
    {
        "index": 2,
        "name": "Senior Clerk",
        "name_gu": "સિનીયર ક્લાર્ક",
        "xp_required": 350,
        "badge": "📁",
        "description": "Departmental operational supervisor & file verifier"
    },
    {
        "index": 3,
        "name": "Nayab Mamlatdar",
        "name_gu": "નાયબ મામલતદાર",
        "xp_required": 600,
        "badge": "⚖️",
        "description": "Sub-divisional revenue and executive administrative officer"
    },
    {
        "index": 4,
        "name": "Mamlatdar",
        "name_gu": "મામલતદાર",
        "xp_required": 900,
        "badge": "🏛️",
        "description": "Taluka Executive Magistrate and head revenue officer"
    },
    {
        "index": 5,
        "name": "Section Officer",
        "name_gu": "સેક્શન ઓફિસર",
        "xp_required": 1300,
        "badge": "🏢",
        "description": "State Secretariat gazetted officer & policy branch coordinator"
    },
    {
        "index": 6,
        "name": "Deputy Collector",
        "name_gu": "નાયબ કલેક્ટર",
        "xp_required": 1800,
        "badge": "⭐",
        "description": "Sub-Divisional Magistrate (GAS Class-1 Senior Officer)"
    },
    {
        "index": 7,
        "name": "District Collector",
        "name_gu": "જિલ્લા કલેક્ટર",
        "xp_required": 2500,
        "badge": "👑",
        "description": "District Magistrate & Principal Executive (IAS cadre apex rank)"
    },
]


class RankClimbService:
    """Core business logic for Sarkari Safar Rank Climb gameplay, XP tracking, and ladder progression."""

    @staticmethod
    def get_rank_info_by_xp(xp: int) -> Tuple[Dict[str, Any], Optional[Dict[str, Any]], Optional[int], float]:
        """
        Determines current rank, next rank, XP needed for next rank, and progress percentage.
        """
        safe_xp = max(0, xp)
        current_rank = SARKARI_RANKS[0]
        next_rank = None

        for i, r in enumerate(SARKARI_RANKS):
            if safe_xp >= r["xp_required"]:
                current_rank = r
            else:
                next_rank = r
                break

        cur_idx = current_rank["index"]
        if cur_idx < len(SARKARI_RANKS) - 1:
            next_rank = SARKARI_RANKS[cur_idx + 1]
            xp_needed = next_rank["xp_required"] - safe_xp
            span = next_rank["xp_required"] - current_rank["xp_required"]
            earned_in_tier = safe_xp - current_rank["xp_required"]
            prog = round((earned_in_tier / span) * 100, 1) if span > 0 else 100.0
            prog = min(100.0, max(0.0, prog))
        else:
            next_rank = None
            xp_needed = None
            prog = 100.0

        return current_rank, next_rank, xp_needed, prog

    @staticmethod
    async def get_user_xp_profile(user_id: str) -> UserXPProfile:
        """Fetches the candidate's total XP, current rank, and progress bar percentage."""
        async with get_db_connection() as db:
            cur = await db.execute("""
                SELECT total_xp, rank_index, all_time_best_streak, total_rank_climb_sessions, last_session_date
                FROM user_xp WHERE user_id = ?
            """, (user_id,))
            row = await cur.fetchone()

            if not row:
                # Default initialize for candidate
                now_iso = datetime.now(IST).isoformat()
                await db.execute("""
                    INSERT INTO user_xp (user_id, total_xp, rank_index, all_time_best_streak, total_rank_climb_sessions, updated_at)
                    VALUES (?, 0, 0, 0, 0, ?)
                    ON CONFLICT(user_id) DO NOTHING
                """, (user_id, now_iso))
                await db.commit()
                total_xp = 0
                best_streak = 0
                total_sessions = 0
                last_date = None
            else:
                total_xp = row["total_xp"]
                best_streak = row["all_time_best_streak"]
                total_sessions = row["total_rank_climb_sessions"]
                last_date = row["last_session_date"]

        cur_rank, nxt_rank, xp_needed, prog = RankClimbService.get_rank_info_by_xp(total_xp)

        return UserXPProfile(
            user_id=user_id,
            total_xp=total_xp,
            rank_index=cur_rank["index"],
            rank_name=cur_rank["name"],
            rank_name_gu=cur_rank["name_gu"],
            rank_badge=cur_rank["badge"],
            next_rank_name=nxt_rank["name"] if nxt_rank else None,
            next_rank_xp=nxt_rank["xp_required"] if nxt_rank else None,
            xp_needed_for_next=xp_needed,
            progress_percentage=prog,
            all_time_best_streak=best_streak,
            total_sessions_played=total_sessions,
            last_session_date=last_date,
        )

    @staticmethod
    async def start_session(user_id: str, request: RankClimbStartRequest) -> RankClimbStartResponse:
        """
        Generates 10 exam-aligned MCQs and initializes an active Rank Climb session.
        """
        bp = get_blueprint(request.exam_id)
        if not bp:
            raise ValueError(f"Blueprint for exam '{request.exam_id}' not found.")

        session_id = f"rc_{uuid.uuid4().hex[:12]}"
        now_iso = datetime.now(IST).isoformat()

        # Generate questions via LangGraph agent
        graph = get_generator_graph()
        initial_state = {
            "exam_id": request.exam_id,
            "mode": "custom",
            "language": request.language,
            "difficulty": "medium",
            "total_questions": request.question_count,
            "chunk_size": 5,
            "subject_overrides": {},
            "request_id": session_id,
            "custom_topics": ["General Knowledge", "Gujarat History & Geography", "Reasoning & Mental Ability", "Quantitative Aptitude"],
            "custom_topics_text": "Comprehensive multi-subject speed test round",
            "grounding_notes": "Focus on high-yield, engaging multiple-choice questions with clear explanations.",
            "chunk_tasks": [],
            "worker_outputs": [],
            "final_questions": [],
            "total_generated": 0,
            "tokens_used": {},
            "error": None
        }

        try:
            result = await graph.ainvoke(initial_state, config={"configurable": {"thread_id": session_id}})
            questions: List[MCQQuestion] = result.get("final_questions", [])
        except Exception as e:
            logger.warning(f"[RankClimb] LangGraph question generation fallback: {e}")
            questions = []

        # Fallback question bank if needed
        if not questions or len(questions) < request.question_count:
            async with get_db_connection() as db:
                cur = await db.execute("""
                    SELECT id, exam_id, subject, topic, difficulty, language, marks, negative_marks,
                           question_text, options_json, correct_option_id, explanation, bloom_taxonomy_level
                    FROM question_bank
                    WHERE exam_id = ? AND language = ?
                    ORDER BY RANDOM() LIMIT ?
                """, (request.exam_id, request.language, request.question_count))
                rows = await cur.fetchall()

                if rows and len(rows) >= 5:
                    questions = [
                        MCQQuestion(
                            id=r["id"],
                            exam_id=r["exam_id"],
                            subject=r["subject"],
                            topic=r["topic"],
                            difficulty=r["difficulty"],
                            language=r["language"],
                            marks=r["marks"],
                            negative_marks=r["negative_marks"],
                            question_text=r["question_text"],
                            options=json.loads(r["options_json"]),
                            correct_option_id=r["correct_option_id"],
                            explanation=r["explanation"],
                            bloom_taxonomy_level=r["bloom_taxonomy_level"]
                        )
                        for r in rows
                    ]

        if not questions:
            raise RuntimeError("Could not generate questions for this exam track. Please verify your connection or try another exam.")

        # Persist new Rank Climb session in SQLite
        questions_dict = [q.model_dump() for q in questions]
        async with get_db_connection() as db:
            await db.execute("""
                INSERT INTO rank_climb_sessions (
                    session_id, user_id, exam_id, language, status, current_index,
                    total_questions, questions_json, answers_history_json,
                    xp_gained, xp_penalty, correct_count, wrong_count, streak, max_streak,
                    started_at
                ) VALUES (?, ?, ?, ?, 'in_progress', 0, ?, ?, '[]', 0, 0, 0, 0, 0, 0, ?)
            """, (
                session_id,
                user_id,
                request.exam_id,
                request.language,
                len(questions),
                json.dumps(questions_dict, ensure_ascii=False),
                now_iso
            ))
            await db.commit()

        # Fetch profile
        profile = await RankClimbService.get_user_xp_profile(user_id)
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
            options=first_q.options
        )

        logger.info(f"[RankClimb] Started session {session_id} for user {user_id} ({len(questions)} questions)")
        return RankClimbStartResponse(
            session_id=session_id,
            exam_id=request.exam_id,
            exam_title=bp.title,
            current_index=0,
            total_questions=len(questions),
            first_question=first_public,
            xp_profile=profile,
            time_limit_per_question_seconds=15
        )

    @staticmethod
    async def submit_answer(user_id: str, request: RankClimbAnswerRequest) -> RankClimbAnswerResponse:
        """
        Evaluates the answer under the countdown timer, computes XP with speed & streak multipliers,
        detects rank-up events, and returns the next question or completes the round.
        """
        now_iso = datetime.now(IST).isoformat()

        async with get_db_connection() as db:
            cur = await db.execute("""
                SELECT session_id, user_id, exam_id, language, status, current_index,
                       total_questions, questions_json, answers_history_json,
                       xp_gained, xp_penalty, correct_count, wrong_count, streak, max_streak
                FROM rank_climb_sessions WHERE session_id = ?
            """, (request.session_id,))
            row = await cur.fetchone()

            if not row:
                raise ValueError("Rank climb session not found.")
            if row["user_id"] != user_id:
                raise ValueError("Unauthorized: This session belongs to another candidate.")
            if row["status"] != "in_progress":
                raise ValueError(f"Session is already {row['status']}.")

            raw_questions = json.loads(row["questions_json"])
            questions = [MCQQuestion.model_validate(q) for q in raw_questions]
            history = json.loads(row["answers_history_json"])
            cur_idx = row["current_index"]

            # Locate target question
            target_question = None
            for q in questions:
                if q.id == request.question_id:
                    target_question = q
                    break
            if not target_question:
                target_question = questions[min(cur_idx, len(questions) - 1)]

            # Grade question
            is_timeout = request.selected_option_id.upper() in ["TIMEOUT", "TIME_UP", "-1"]
            is_correct = False
            if not is_timeout:
                is_correct = (request.selected_option_id.strip().upper() == target_question.correct_option_id.strip().upper())

            # XP & Bonus Math
            base_xp = 0
            speed_bonus = 0
            streak_bonus = 0
            penalty = 0

            if is_correct:
                base_xp = 20
                time_taken = min(15.0, max(0.0, request.time_spent_seconds))
                time_remaining = max(0.0, 15.0 - time_taken)
                speed_bonus = round((time_remaining / 15.0) * 15.0)  # 0 to +15 XP
                new_streak = row["streak"] + 1
                streak_bonus = min(new_streak * 2, 20)  # up to +20 XP
                net_xp_change = base_xp + speed_bonus + streak_bonus
                new_correct_count = row["correct_count"] + 1
                new_wrong_count = row["wrong_count"]
                new_xp_gained = row["xp_gained"] + net_xp_change
                new_xp_penalty = row["xp_penalty"]
            else:
                new_streak = 0
                penalty = 5
                net_xp_change = -penalty
                new_correct_count = row["correct_count"]
                new_wrong_count = row["wrong_count"] + 1
                new_xp_gained = row["xp_gained"]
                new_xp_penalty = row["xp_penalty"] + penalty

            new_max_streak = max(row["max_streak"], new_streak)

            # Record answer in session history
            history.append({
                "question_id": target_question.id,
                "selected_option_id": request.selected_option_id,
                "correct_option_id": target_question.correct_option_id,
                "is_correct": is_correct,
                "time_spent_seconds": request.time_spent_seconds,
                "net_xp_change": net_xp_change,
                "streak": new_streak,
                "answered_at": now_iso
            })

            # Check for round completion
            next_idx = cur_idx + 1
            is_completed = (next_idx >= len(questions))
            new_status = "completed" if is_completed else "in_progress"

            # Update session row
            await db.execute("""
                UPDATE rank_climb_sessions
                SET current_index = ?,
                    status = ?,
                    answers_history_json = ?,
                    xp_gained = ?,
                    xp_penalty = ?,
                    correct_count = ?,
                    wrong_count = ?,
                    streak = ?,
                    max_streak = ?,
                    completed_at = ?
                WHERE session_id = ?
            """, (
                next_idx,
                new_status,
                json.dumps(history, ensure_ascii=False),
                new_xp_gained,
                new_xp_penalty,
                new_correct_count,
                new_wrong_count,
                new_streak,
                new_max_streak,
                now_iso if is_completed else None,
                request.session_id
            ))

            # Fetch current candidate XP to detect rank up
            cur_user = await db.execute("SELECT total_xp, rank_index, all_time_best_streak, total_rank_climb_sessions FROM user_xp WHERE user_id = ?", (user_id,))
            user_xp_row = await cur_user.fetchone()

            if user_xp_row:
                old_total_xp = user_xp_row["total_xp"]
                old_best_streak = user_xp_row["all_time_best_streak"]
                old_total_sessions = user_xp_row["total_rank_climb_sessions"]
            else:
                old_total_xp = 0
                old_best_streak = 0
                old_total_sessions = 0

            new_total_xp = max(0, old_total_xp + net_xp_change)
            new_all_time_best = max(old_best_streak, new_streak)
            increment_session = 1 if is_completed else 0

            old_rank, _, _, _ = RankClimbService.get_rank_info_by_xp(old_total_xp)
            new_rank, _, _, _ = RankClimbService.get_rank_info_by_xp(new_total_xp)

            rank_up = (new_rank["index"] > old_rank["index"])

            # Update user_xp table
            await db.execute("""
                INSERT INTO user_xp (user_id, total_xp, rank_index, all_time_best_streak, total_rank_climb_sessions, last_session_date, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    total_xp = excluded.total_xp,
                    rank_index = excluded.rank_index,
                    all_time_best_streak = excluded.all_time_best_streak,
                    total_rank_climb_sessions = user_xp.total_rank_climb_sessions + ?,
                    last_session_date = excluded.last_session_date,
                    updated_at = excluded.updated_at
            """, (
                user_id,
                new_total_xp,
                new_rank["index"],
                new_all_time_best,
                old_total_sessions + increment_session,
                now_iso[:10],
                now_iso,
                increment_session
            ))
            await db.commit()

        # Build next question public payload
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
                options=nq.options
            )

        return RankClimbAnswerResponse(
            question_id=target_question.id,
            is_correct=is_correct,
            correct_option_id=target_question.correct_option_id,
            explanation=target_question.explanation,
            base_xp=base_xp,
            speed_bonus_xp=speed_bonus,
            streak_bonus_xp=streak_bonus,
            penalty_xp=penalty,
            net_xp_gained=net_xp_change,
            current_streak=new_streak,
            is_best_streak=(new_streak == new_max_streak and new_streak > 1),
            total_xp_now=new_total_xp,
            rank_up=rank_up,
            old_rank_name=old_rank["name"] if rank_up else None,
            new_rank_name=new_rank["name"] if rank_up else None,
            new_rank_badge=new_rank["badge"] if rank_up else None,
            next_question=next_public,
            next_index=next_idx,
            total_questions=len(questions),
            is_round_completed=is_completed
        )

    @staticmethod
    async def get_session_summary(user_id: str, session_id: str) -> RankClimbEndResponse:
        """Fetches the final report of a completed Rank Climb round."""
        async with get_db_connection() as db:
            cur = await db.execute("""
                SELECT session_id, user_id, exam_id, status, total_questions,
                       xp_gained, xp_penalty, correct_count, wrong_count, max_streak
                FROM rank_climb_sessions WHERE session_id = ?
            """, (session_id,))
            row = await cur.fetchone()

            if not row:
                raise ValueError("Session not found.")

        bp = get_blueprint(row["exam_id"])
        exam_title = bp.title if bp else row["exam_id"].replace("_", " ").title()

        profile = await RankClimbService.get_user_xp_profile(user_id)
        tot = row["total_questions"]
        cor = row["correct_count"]
        acc = round((cor / tot * 100), 1) if tot > 0 else 0.0
        net_xp = row["xp_gained"] - row["xp_penalty"]

        return RankClimbEndResponse(
            session_id=session_id,
            exam_id=row["exam_id"],
            exam_title=exam_title,
            total_questions=tot,
            correct_count=cor,
            wrong_count=row["wrong_count"],
            accuracy_percentage=acc,
            best_streak_this_session=row["max_streak"],
            round_xp_gained=row["xp_gained"],
            round_xp_penalty=row["xp_penalty"],
            net_round_xp=net_xp,
            total_xp_now=profile.total_xp,
            final_rank_name=profile.rank_name,
            final_rank_name_gu=profile.rank_name_gu,
            final_rank_badge=profile.rank_badge,
            next_rank_name=profile.next_rank_name,
            xp_to_next_rank=profile.xp_needed_for_next,
            rank_ups_achieved=0,
            xp_profile=profile
        )

    @staticmethod
    async def get_leaderboard(user_id: Optional[str] = None, limit: int = 25) -> RankClimbLeaderboardResponse:
        """Fetches top candidates on the Sarkari Safar leaderboard ordered by total XP."""
        entries: List[LeaderboardEntry] = []
        user_standing: Optional[LeaderboardEntry] = None

        async with get_db_connection() as db:
            cur = await db.execute("""
                SELECT u.user_id, u.name, x.total_xp, x.all_time_best_streak, x.total_rank_climb_sessions
                FROM user_xp x
                JOIN users u ON x.user_id = u.user_id
                ORDER BY x.total_xp DESC, x.all_time_best_streak DESC
                LIMIT ?
            """, (limit,))
            rows = await cur.fetchall()

            cur_count = await db.execute("SELECT COUNT(*) as total FROM user_xp WHERE total_xp > 0")
            count_row = await cur_count.fetchone()
            total_players = count_row["total"] if count_row else 0

            for i, r in enumerate(rows, start=1):
                rk, _, _, _ = RankClimbService.get_rank_info_by_xp(r["total_xp"])
                entry = LeaderboardEntry(
                    rank_position=i,
                    user_id=r["user_id"],
                    name=r["name"],
                    total_xp=r["total_xp"],
                    rank_name=rk["name"],
                    rank_badge=rk["badge"],
                    all_time_best_streak=r["all_time_best_streak"],
                    total_sessions_played=r["total_rank_climb_sessions"]
                )
                entries.append(entry)
                if user_id and r["user_id"] == user_id:
                    user_standing = entry

            # Fallback: If user is logged in but not in the top `limit`, query their exact position
            if user_id and not user_standing:
                cur_user = await db.execute("""
                    SELECT u.user_id, u.name, x.total_xp, x.all_time_best_streak, x.total_rank_climb_sessions
                    FROM user_xp x
                    JOIN users u ON x.user_id = u.user_id
                    WHERE x.user_id = ?
                """, (user_id,))
                user_row = await cur_user.fetchone()
                if user_row:
                    cur_rank = await db.execute("""
                        SELECT COUNT(*) + 1 as rank_pos
                        FROM user_xp
                        WHERE total_xp > ? OR (total_xp = ? AND all_time_best_streak > ?)
                    """, (user_row["total_xp"], user_row["total_xp"], user_row["all_time_best_streak"]))
                    rank_row = await cur_rank.fetchone()
                    rank_pos = rank_row["rank_pos"] if rank_row else (total_players or 1)

                    rk, _, _, _ = RankClimbService.get_rank_info_by_xp(user_row["total_xp"])
                    user_standing = LeaderboardEntry(
                        rank_position=rank_pos,
                        user_id=user_row["user_id"],
                        name=user_row["name"],
                        total_xp=user_row["total_xp"],
                        rank_name=rk["name"],
                        rank_badge=rk["badge"],
                        all_time_best_streak=user_row["all_time_best_streak"],
                        total_sessions_played=user_row["total_rank_climb_sessions"]
                    )

        return RankClimbLeaderboardResponse(
            leaderboard=entries,
            user_standing=user_standing,
            total_players=total_players
        )


rank_climb_service = RankClimbService()
