# agent/Admin_Engine/service.py
# Business Logic & Database Aggregations for Feature F13: Admin Dashboard API.

from __future__ import annotations

import os
import io
import csv
import json
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, List, Optional

from config.logger import logger
from config.database import get_db_connection
from config.blueprint_store import get_blueprint, load_all_blueprints
from config.auth_security import hash_password
from agent.Rank_Climb_Engine.service import SARKARI_RANKS
from constants import DB_PATH
from model.admin_schema import (
    AdminOverviewKPIs,
    ExamPopularityStats,
    DailyTokenUsage,
    NodeTokenUsage,
    AdminTokenCostAnalytics,
    AdminCandidateSummary,
    PaginatedCandidatesResponse,
    AdminLiveSessionFeed,
    TargetExamDistribution,
    AdminDashboardResponse,
    AdminSessionDetail,
    AdminSubjectPerformance,
    AdminCandidateDetailResponse,
    AdminSessionQuestionItem,
    AdminSessionInspectionResponse,
)

IST = timezone(timedelta(hours=5, minutes=30))

# Gemini 2.5 Flash standard pricing tiers (per million tokens)
INPUT_PRICE_PER_M = 0.075    # $0.075 / 1M prompt tokens
OUTPUT_PRICE_PER_M = 0.30    # $0.30 / 1M completion tokens
USD_TO_INR = 85.0            # Estimated exchange rate for reporting


def _calc_cost(prompt_tokens: int, completion_tokens: int) -> tuple[float, float]:
    """Calculates estimated cost in USD and INR with zero/None safety guards."""
    p = max(0, prompt_tokens or 0)
    c = max(0, completion_tokens or 0)
    usd = (p / 1_000_000.0 * INPUT_PRICE_PER_M) + (c / 1_000_000.0 * OUTPUT_PRICE_PER_M)
    inr = usd * USD_TO_INR
    return round(usd, 4), round(inr, 2)


class AdminService:
    """Provides high-performance aggregation queries and diagnostics for system administration."""

    @staticmethod
    async def get_dashboard_overview() -> AdminDashboardResponse:
        """Computes the primary consolidated Admin Dashboard payload."""
        now = datetime.now(IST)
        today_prefix = now.strftime("%Y-%m-%d")
        week_ago_prefix = (now - timedelta(days=7)).strftime("%Y-%m-%d")

        async with get_db_connection() as db:
            # 1. Total & New Candidates
            cur_users = await db.execute("SELECT COUNT(*) as total FROM users")
            total_users = (await cur_users.fetchone())["total"]

            cur_today_users = await db.execute(
                "SELECT COUNT(*) as cnt FROM users WHERE substr(created_at, 1, 10) >= ?", (today_prefix,)
            )
            today_users = (await cur_today_users.fetchone())["cnt"]

            cur_week_users = await db.execute(
                "SELECT COUNT(*) as cnt FROM users WHERE substr(created_at, 1, 10) >= ?", (week_ago_prefix,)
            )
            week_users = (await cur_week_users.fetchone())["cnt"]

            # 2. Target Exam Distribution
            cur_target = await db.execute("""
                SELECT target_exam, COUNT(*) as cnt 
                FROM users 
                GROUP BY target_exam 
                ORDER BY cnt DESC
            """)
            target_rows = await cur_target.fetchall()
            target_distribution: List[TargetExamDistribution] = []
            for tr in target_rows:
                texam = tr["target_exam"] or "gsssb_staff_nurse"
                bp = get_blueprint(texam)
                title = bp.title if bp else texam.replace("_", " ").title()
                pct = round((tr["cnt"] / total_users * 100), 1) if total_users > 0 else 0.0
                target_distribution.append(
                    TargetExamDistribution(
                        target_exam=texam,
                        exam_title=title,
                        candidate_count=tr["cnt"],
                        percentage=pct
                    )
                )

            # 3. Test Sessions Aggregations
            cur_sim = await db.execute("""
                SELECT COUNT(*) as total,
                       SUM(CASE WHEN status = 'submitted' THEN 1 ELSE 0 END) as submitted_cnt,
                       SUM(CASE WHEN substr(started_at, 1, 10) = ? THEN 1 ELSE 0 END) as today_cnt,
                       SUM(CASE WHEN substr(submitted_at, 1, 10) = ? THEN 1 ELSE 0 END) as today_sub_cnt
                FROM exam_sessions
            """, (today_prefix, today_prefix))
            sim_stats = await cur_sim.fetchone()
            total_sim = sim_stats["total"] or 0
            sub_sim = sim_stats["submitted_cnt"] or 0
            today_sim = sim_stats["today_cnt"] or 0
            today_sub_sim = sim_stats["today_sub_cnt"] or 0

            cur_prac = await db.execute("""
                SELECT COUNT(*) as total,
                       SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as completed_cnt,
                       SUM(CASE WHEN substr(started_at, 1, 10) = ? OR substr(updated_at, 1, 10) = ? THEN 1 ELSE 0 END) as today_cnt,
                       SUM(CASE WHEN status = 'completed' AND substr(updated_at, 1, 10) = ? THEN 1 ELSE 0 END) as today_comp_cnt
                FROM practice_sessions
            """, (today_prefix, today_prefix, today_prefix))
            prac_stats = await cur_prac.fetchone()
            total_prac = prac_stats["total"] or 0
            today_prac = prac_stats["today_cnt"] or 0
            today_sub_prac = prac_stats["today_comp_cnt"] or 0

            total_sessions = total_sim + total_prac
            active_today = today_sim + today_prac
            completed_today = today_sub_sim + today_sub_prac
            completion_rate = round((sub_sim / total_sim * 100), 1) if total_sim > 0 else 0.0

            # 4. Question Bank Count
            cur_qb = await db.execute("SELECT COUNT(*) as total FROM question_bank")
            total_qb = (await cur_qb.fetchone())["total"] or 0

            # 5. Token Usage & Cost
            cur_tokens = await db.execute("""
                SELECT SUM(prompt_tokens) as p_tokens,
                       SUM(completion_tokens) as c_tokens,
                       SUM(total_tokens) as t_tokens
                FROM token_logs
            """)
            token_stats = await cur_tokens.fetchone()
            p_tok = token_stats["p_tokens"] or 0
            c_tok = token_stats["c_tokens"] or 0
            tot_tok = token_stats["t_tokens"] or (p_tok + c_tok)
            cost_usd, cost_inr = _calc_cost(p_tok, c_tok)

            kpis = AdminOverviewKPIs(
                total_registered_candidates=total_users,
                new_candidates_today=today_users,
                new_candidates_this_week=week_users,
                total_test_sessions=total_sessions,
                total_simulations=total_sim,
                total_practice_drills=total_prac,
                active_sessions_today=active_today,
                completed_sessions_today=completed_today,
                completion_rate_percentage=completion_rate,
                total_questions_in_bank=total_qb,
                total_tokens_consumed=tot_tok,
                estimated_total_cost_usd=cost_usd,
                estimated_total_cost_inr=cost_inr
            )

            # 6. Database Health & File Size
            from constants import DATABASE_URL
            is_pg = bool(DATABASE_URL and (DATABASE_URL.startswith("postgres://") or DATABASE_URL.startswith("postgresql://")))
            db_size_bytes = os.path.getsize(DB_PATH) if (not is_pg and os.path.exists(DB_PATH)) else 0
            cur_tl = await db.execute("SELECT COUNT(*) as c FROM token_logs")
            tl_row = await cur_tl.fetchone()
            total_tl = tl_row["c"] if tl_row else 0

            db_status = {
                "engine": "Cloud PostgreSQL (Neon/Supabase)" if is_pg else "SQLite 3 (WAL Mode)",
                "database_path": "Cloud Database" if is_pg else DB_PATH,
                "file_size_mb": round(db_size_bytes / (1024 * 1024), 2) if not is_pg else "Cloud Managed",
                "total_users_rows": total_users,
                "total_exam_sessions_rows": total_sim,
                "total_practice_sessions_rows": total_prac,
                "total_token_log_entries": total_tl,
                "total_loaded_blueprints": len(load_all_blueprints()),
            }

        # 7. Popularity Breakdown (Top 5)
        top_exams = (await AdminService.get_exam_popularity_analytics())[:5]

        # 8. Recent 7 Days Token Time Series
        token_trend = (await AdminService.get_token_cost_analytics(days=7)).daily_trend

        # 9. Live Session Feed (Top 15)
        live_feed = await AdminService.get_recent_activity_feed(limit=15)

        return AdminDashboardResponse(
            kpis=kpis,
            target_exam_distribution=target_distribution,
            top_attempted_exams=top_exams,
            recent_7_days_tokens=token_trend,
            live_activity_feed=live_feed,
            database_status=db_status
        )

    @staticmethod
    async def get_exam_popularity_analytics() -> List[ExamPopularityStats]:
        """Aggregates attempt counts, scores, and completion rates grouped by exam blueprint (Database-Agnostic)."""
        async with get_db_connection() as db:
            cur_sim = await db.execute("""
                SELECT exam_id, status, score_summary_json
                FROM exam_sessions
            """)
            sim_rows = await cur_sim.fetchall()

            cur_prac = await db.execute("""
                SELECT exam_id, status, current_score, correct_count, wrong_count
                FROM practice_sessions
            """)
            prac_rows = await cur_prac.fetchall()

        exam_map: Dict[str, Dict[str, Any]] = {}

        for r in sim_rows:
            eid = r["exam_id"] or "general"
            if eid not in exam_map:
                exam_map[eid] = {"sim_total": 0, "sim_comp": 0, "prac_total": 0, "prac_comp": 0, "scores": [], "accuracies": []}
            exam_map[eid]["sim_total"] += 1
            if r["status"] == "submitted":
                exam_map[eid]["sim_comp"] += 1
                raw_score = r["score_summary_json"]
                if raw_score:
                    try:
                        score_data = json.loads(raw_score) if isinstance(raw_score, str) else (raw_score if isinstance(raw_score, dict) else {})
                        if "marks_obtained" in score_data and score_data["marks_obtained"] is not None:
                            exam_map[eid]["scores"].append(float(score_data["marks_obtained"]))
                        if "accuracy_percentage" in score_data and score_data["accuracy_percentage"] is not None:
                            exam_map[eid]["accuracies"].append(float(score_data["accuracy_percentage"]))
                    except Exception:
                        pass

        for pr in prac_rows:
            eid = pr["exam_id"] or "general"
            if eid not in exam_map:
                exam_map[eid] = {"sim_total": 0, "sim_comp": 0, "prac_total": 0, "prac_comp": 0, "scores": [], "accuracies": []}
            exam_map[eid]["prac_total"] += 1
            if pr["status"] == "completed":
                exam_map[eid]["prac_comp"] += 1

            if pr["current_score"] is not None:
                exam_map[eid]["scores"].append(float(pr["current_score"]))

            cor = pr["correct_count"] or 0
            wro = pr["wrong_count"] or 0
            if (cor + wro) > 0:
                exam_map[eid]["accuracies"].append(round((cor / (cor + wro) * 100.0), 1))

        popularity_list: List[ExamPopularityStats] = []
        for eid, data in exam_map.items():
            bp = get_blueprint(eid)
            title = bp.title if bp else eid.replace("_", " ").title()

            tot_attempts = data["sim_total"] + data["prac_total"]
            tot_comp = data["sim_comp"] + data["prac_comp"]
            comp_rate = round((tot_comp / tot_attempts * 100), 1) if tot_attempts > 0 else 0.0
            avg_sc = round(sum(data["scores"]) / len(data["scores"]), 2) if data["scores"] else 0.0
            avg_ac = round(sum(data["accuracies"]) / len(data["accuracies"]), 1) if data["accuracies"] else 0.0

            popularity_list.append(
                ExamPopularityStats(
                    exam_id=eid,
                    title=title,
                    total_attempts=tot_attempts,
                    simulation_attempts=data["sim_total"],
                    practice_attempts=data["prac_total"],
                    completed_attempts=tot_comp,
                    completion_rate=comp_rate,
                    average_score=avg_sc,
                    average_accuracy=avg_ac
                )
            )

        # Sort by total attempts desc
        popularity_list.sort(key=lambda x: x.total_attempts, reverse=True)
        return popularity_list

    @staticmethod
    async def get_token_cost_analytics(days: int = 30) -> AdminTokenCostAnalytics:
        """Computes daily token consumption trends and node-level distribution."""
        start_date = (datetime.now(IST) - timedelta(days=days)).strftime("%Y-%m-%d")

        async with get_db_connection() as db:
            # Overall totals
            cur_totals = await db.execute("""
                SELECT SUM(prompt_tokens) as p_tok,
                       SUM(completion_tokens) as c_tok,
                       SUM(total_tokens) as t_tok,
                       COUNT(*) as call_count
                FROM token_logs
            """)
            tot_row = await cur_totals.fetchone()
            p_total = tot_row["p_tok"] or 0
            c_total = tot_row["c_tok"] or 0
            grand_total = tot_row["t_tok"] or (p_total + c_total)
            calls_total = tot_row["call_count"] or 0
            total_usd, total_inr = _calc_cost(p_total, c_total)

            # Daily breakdown
            cur_daily = await db.execute("""
                SELECT substr(created_at, 1, 10) as day_date,
                       SUM(prompt_tokens) as p_tok,
                       SUM(completion_tokens) as c_tok,
                       SUM(total_tokens) as t_tok,
                       COUNT(*) as call_count
                FROM token_logs
                WHERE substr(created_at, 1, 10) >= ?
                GROUP BY day_date
                ORDER BY day_date DESC
            """, (start_date,))
            daily_rows = await cur_daily.fetchall()

            daily_trend: List[DailyTokenUsage] = []
            for dr in daily_rows:
                dp = dr["p_tok"] or 0
                dc = dr["c_tok"] or 0
                dt = dr["t_tok"] or (dp + dc)
                d_usd, d_inr = _calc_cost(dp, dc)
                daily_trend.append(
                    DailyTokenUsage(
                        date=dr["day_date"],
                        prompt_tokens=dp,
                        completion_tokens=dc,
                        total_tokens=dt,
                        call_count=dr["call_count"],
                        estimated_cost_usd=d_usd,
                        estimated_cost_inr=d_inr
                    )
                )

            # Node breakdown
            cur_nodes = await db.execute("""
                SELECT node_name, model_name,
                       SUM(prompt_tokens) as p_tok,
                       SUM(completion_tokens) as c_tok,
                       SUM(total_tokens) as t_tok,
                       COUNT(*) as call_count
                FROM token_logs
                GROUP BY node_name, model_name
                ORDER BY t_tok DESC
            """)
            node_rows = await cur_nodes.fetchall()

            node_breakdown: List[NodeTokenUsage] = []
            for nr in node_rows:
                np = nr["p_tok"] or 0
                nc = nr["c_tok"] or 0
                nt = nr["t_tok"] or (np + nc)
                pct = round((nt / grand_total * 100), 1) if grand_total > 0 else 0.0
                node_breakdown.append(
                    NodeTokenUsage(
                        node_name=nr["node_name"],
                        model_name=nr["model_name"],
                        prompt_tokens=np,
                        completion_tokens=nc,
                        total_tokens=nt,
                        call_count=nr["call_count"],
                        percentage_of_total=pct
                    )
                )

        return AdminTokenCostAnalytics(
            grand_total_tokens=grand_total,
            total_prompt_tokens=p_total,
            total_completion_tokens=c_total,
            total_call_count=calls_total,
            estimated_cost_usd=total_usd,
            estimated_cost_inr=total_inr,
            daily_trend=daily_trend,
            node_breakdown=node_breakdown
        )

    @staticmethod
    async def get_candidates_list(page: int = 1, limit: int = 20, search: Optional[str] = None) -> PaginatedCandidatesResponse:
        """Returns paginated candidate records with aggregate test statistics and search support."""
        page = max(1, page)
        limit = max(1, min(100, limit))
        offset = max(0, (page - 1) * limit)
        search_filter = f"%{search.strip().lower()}%" if search and search.strip() else None

        async with get_db_connection() as db:
            # Count total matching users
            if search_filter:
                cur_cnt = await db.execute("""
                    SELECT COUNT(*) as total 
                    FROM users 
                    WHERE lower(name) LIKE ? OR lower(email) LIKE ?
                """, (search_filter, search_filter))
            else:
                cur_cnt = await db.execute("SELECT COUNT(*) as total FROM users")
            total_count = (await cur_cnt.fetchone())["total"]

            # Fetch users
            if search_filter:
                cur_users = await db.execute("""
                    SELECT user_id, name, email, target_exam, preferred_language, auth_provider, created_at, updated_at
                    FROM users
                    WHERE lower(name) LIKE ? OR lower(email) LIKE ?
                    ORDER BY created_at DESC
                    LIMIT ? OFFSET ?
                """, (search_filter, search_filter, limit, offset))
            else:
                cur_users = await db.execute("""
                    SELECT user_id, name, email, target_exam, preferred_language, auth_provider, created_at, updated_at
                    FROM users
                    ORDER BY created_at DESC
                    LIMIT ? OFFSET ?
                """, (limit, offset))
            user_rows = await cur_users.fetchall()

            candidates_list: List[AdminCandidateSummary] = []
            for u in user_rows:
                uid = u["user_id"]

                # Aggregate simulation tests
                cur_u_sim = await db.execute("""
                    SELECT score_summary_json
                    FROM exam_sessions WHERE user_id = ?
                """, (uid,))
                s_rows = await cur_u_sim.fetchall()
                s_cnt = len(s_rows)
                s_q_cnt = 0
                s_c_cnt = 0
                for sr in s_rows:
                    raw_sc = sr["score_summary_json"]
                    if raw_sc:
                        try:
                            s_data = json.loads(raw_sc) if isinstance(raw_sc, str) else (raw_sc if isinstance(raw_sc, dict) else {})
                            s_q_cnt += int(s_data.get("attempted_count", 0) or 0)
                            s_c_cnt += int(s_data.get("correct_count", 0) or 0)
                        except Exception:
                            pass

                # Aggregate practice tests
                cur_u_prac = await db.execute("""
                    SELECT COUNT(*) as cnt,
                           SUM(correct_count + wrong_count) as q_cnt,
                           SUM(correct_count) as c_cnt
                    FROM practice_sessions WHERE user_id = ?
                """, (uid,))
                p_stat = await cur_u_prac.fetchone()

                tot_tests = s_cnt + (p_stat["cnt"] or 0)
                tot_qs = s_q_cnt + (p_stat["q_cnt"] or 0)
                tot_cor = s_c_cnt + (p_stat["c_cnt"] or 0)
                acc = round((tot_cor / tot_qs * 100), 1) if tot_qs > 0 else 0.0

                candidates_list.append(
                    AdminCandidateSummary(
                        user_id=uid,
                        name=u["name"],
                        email=u["email"],
                        target_exam=u["target_exam"],
                        preferred_language=u["preferred_language"],
                        auth_provider=u["auth_provider"] or "local",
                        total_tests_taken=tot_tests,
                        total_questions_solved=tot_qs,
                        overall_accuracy_percentage=acc,
                        created_at=u["created_at"],
                        last_active_at=u["updated_at"]
                    )
                )

        total_pages = max(1, (total_count + limit - 1) // limit)
        return PaginatedCandidatesResponse(
            total_count=total_count,
            page=page,
            limit=limit,
            total_pages=total_pages,
            candidates=candidates_list
        )

    @staticmethod
    async def get_recent_activity_feed(limit: int = 25) -> List[AdminLiveSessionFeed]:
        """Fetches unified real-time test activity stream across all candidates."""
        limit = max(1, min(100, limit or 25))
        feed: List[AdminLiveSessionFeed] = []

        async with get_db_connection() as db:
            # Simulations
            cur_sim = await db.execute("""
                SELECT es.session_id, es.user_id, es.exam_id, es.status, es.total_marks,
                       es.started_at, es.submitted_at, es.score_summary_json,
                       u.name as user_name, u.email as user_email
                FROM exam_sessions es
                LEFT JOIN users u ON es.user_id = u.user_id
                ORDER BY es.started_at DESC
                LIMIT ?
            """, (limit,))
            sim_rows = await cur_sim.fetchall()

            for r in sim_rows:
                raw_sc = r["score_summary_json"]
                score_data = {}
                if raw_sc:
                    try:
                        score_data = json.loads(raw_sc) if isinstance(raw_sc, str) else (raw_sc if isinstance(raw_sc, dict) else {})
                    except Exception:
                        score_data = {}

                bp = get_blueprint(r["exam_id"])
                title = bp.title if bp else r["exam_id"].replace("_", " ").title()

                sc = score_data.get("marks_obtained", 0.0)
                tot_m = score_data.get("total_marks", float(r["total_marks"] or 100.0))
                acc = score_data.get("accuracy_percentage", 0.0)

                feed.append(
                    AdminLiveSessionFeed(
                        session_id=r["session_id"],
                        user_id=r["user_id"],
                        user_name=r["user_name"] or "Guest Candidate",
                        user_email=r["user_email"] or "guest@practice.portal",
                        exam_id=r["exam_id"],
                        exam_title=title,
                        mode="simulation",
                        status=r["status"].capitalize() if r["status"] else "Unknown",
                        score=round(float(sc or 0.0), 2),
                        total_marks=float(tot_m or 100.0),
                        accuracy_percentage=float(acc or 0.0),
                        started_at=r["started_at"],
                        submitted_at=r["submitted_at"]
                    )
                )

            # Practice drills
            cur_prac = await db.execute("""
                SELECT ps.session_id, ps.user_id, ps.exam_id, ps.status, ps.total_questions,
                       ps.current_score, ps.correct_count, ps.wrong_count,
                       ps.started_at, ps.updated_at,
                       u.name as user_name, u.email as user_email
                FROM practice_sessions ps
                LEFT JOIN users u ON ps.user_id = u.user_id
                ORDER BY ps.started_at DESC
                LIMIT ?
            """, (limit,))
            prac_rows = await cur_prac.fetchall()

            for pr in prac_rows:
                bp = get_blueprint(pr["exam_id"])
                title = bp.title if bp else pr["exam_id"].replace("_", " ").title()

                cor = pr["correct_count"] or 0
                wro = pr["wrong_count"] or 0
                att = cor + wro
                acc = round((cor / att * 100), 1) if att > 0 else 0.0

                feed.append(
                    AdminLiveSessionFeed(
                        session_id=pr["session_id"],
                        user_id=pr["user_id"],
                        user_name=pr["user_name"] or "Guest Candidate",
                        user_email=pr["user_email"] or "guest@practice.portal",
                        exam_id=pr["exam_id"],
                        exam_title=title,
                        mode="practice",
                        status="Completed" if pr["status"] == "completed" else "In Progress",
                        score=float(pr["current_score"] or 0.0),
                        total_marks=float(pr["total_questions"] or 0.0),
                        accuracy_percentage=acc,
                        started_at=pr["started_at"],
                        submitted_at=pr["updated_at"]
                    )
                )

        # Sort combined feed by started_at desc
        feed.sort(key=lambda x: x.started_at, reverse=True)
        return feed[:limit]

    @staticmethod
    async def get_candidate_deep_dive(user_id: str) -> AdminCandidateDetailResponse:
        """Computes comprehensive 360-degree profile, gamification stats, and test history for candidate."""
        async with get_db_connection() as db:
            # 1. User profile
            cur_u = await db.execute("""
                SELECT user_id, name, email, target_exam, preferred_language, auth_provider, created_at, updated_at
                FROM users WHERE user_id = ?
            """, (user_id,))
            u = await cur_u.fetchone()
            if not u:
                raise ValueError(f"Candidate account with ID '{user_id}' was not found.")

            # 2. Gamification XP Profile
            cur_xp = await db.execute("""
                SELECT total_xp, rank_index, all_time_best_streak, total_rank_climb_sessions
                FROM user_xp WHERE user_id = ?
            """, (user_id,))
            xp_row = await cur_xp.fetchone()
            tot_xp = xp_row["total_xp"] if xp_row else 0
            r_idx = xp_row["rank_index"] if xp_row else 0
            best_streak = xp_row["all_time_best_streak"] if xp_row else 0

            rank_title = "Aspirant"
            if 0 <= r_idx < len(SARKARI_RANKS):
                rank_title = f"{SARKARI_RANKS[r_idx]['badge']} {SARKARI_RANKS[r_idx]['name']}"

            # 3. Simulations
            cur_sim = await db.execute("""
                SELECT session_id, exam_id, mode, language, status, total_questions, total_marks,
                       started_at, submitted_at, duration_seconds, score_summary_json
                FROM exam_sessions
                WHERE user_id = ?
                ORDER BY started_at DESC
            """, (user_id,))
            sim_rows = await cur_sim.fetchall()

            # 4. Practice Drills
            cur_prac = await db.execute("""
                SELECT session_id, exam_id, subject, topic, difficulty, language, status,
                       total_questions, correct_count, wrong_count, unattempted_count,
                       current_score, started_at, updated_at
                FROM practice_sessions
                WHERE user_id = ?
                ORDER BY started_at DESC
            """, (user_id,))
            prac_rows = await cur_prac.fetchall()

            # 5. Rank Climb Sessions
            cur_rc = await db.execute("""
                SELECT session_id, exam_id, language, status, total_questions,
                       correct_count, wrong_count, xp_gained, streak, started_at, completed_at
                FROM rank_climb_sessions
                WHERE user_id = ?
                ORDER BY started_at DESC
            """, (user_id,))
            rc_rows = await cur_rc.fetchall()

        all_sessions: List[AdminSessionDetail] = []
        subject_stats: Dict[str, Dict[str, int]] = {}
        tot_q_solved = 0
        tot_correct = 0
        tot_wrong = 0
        tot_duration = 0
        scores_list: List[float] = []

        # Process Simulations
        for s in sim_rows:
            raw_sc = s["score_summary_json"]
            sc_data = {}
            if raw_sc:
                try:
                    sc_data = json.loads(raw_sc) if isinstance(raw_sc, str) else (raw_sc if isinstance(raw_sc, dict) else {})
                except Exception:
                    sc_data = {}

            bp = get_blueprint(s["exam_id"])
            title = bp.title if bp else s["exam_id"].replace("_", " ").title()

            c_cnt = int(sc_data.get("correct_answers") if sc_data.get("correct_answers") is not None else sc_data.get("correct_count", 0) or 0)
            w_cnt = int(sc_data.get("wrong_answers") if sc_data.get("wrong_answers") is not None else sc_data.get("wrong_count", 0) or 0)
            u_cnt = int(sc_data.get("unattempted") if sc_data.get("unattempted") is not None else sc_data.get("unattempted_count", 0) or 0)
            raw_m = sc_data.get("marks_obtained") if sc_data.get("marks_obtained") is not None else sc_data.get("net_score", 0.0)
            score_val = max(0.0, float(raw_m or 0.0))
            tot_m = float(sc_data.get("total_marks", float(s["total_marks"] or 100.0)))
            att = c_cnt + w_cnt
            acc = round((c_cnt / att * 100.0), 1) if att > 0 else float(sc_data.get("accuracy_percentage", 0.0) or 0.0)
            dur = int(s["duration_seconds"] or 0)

            tot_q_solved += att
            tot_correct += c_cnt
            tot_wrong += w_cnt
            tot_duration += dur
            scores_list.append(score_val)

            # Extract subject breakdowns
            subj_breakdowns = sc_data.get("subject_breakdown", [])
            if isinstance(subj_breakdowns, list):
                for sb in subj_breakdowns:
                    s_name = sb.get("subject")
                    if s_name:
                        if s_name not in subject_stats:
                            subject_stats[s_name] = {"attempted": 0, "correct": 0, "wrong": 0}
                        s_att = int(sb.get("attempted", 0) or 0)
                        s_cor = int(sb.get("correct", 0) or 0)
                        subject_stats[s_name]["attempted"] += s_att
                        subject_stats[s_name]["correct"] += s_cor
                        subject_stats[s_name]["wrong"] += max(0, s_att - s_cor)
            elif isinstance(subj_breakdowns, dict):
                for s_name, sb in subj_breakdowns.items():
                    if s_name not in subject_stats:
                        subject_stats[s_name] = {"attempted": 0, "correct": 0, "wrong": 0}
                    s_att = int(sb.get("attempted", 0) or 0)
                    s_cor = int(sb.get("correct", 0) or 0)
                    subject_stats[s_name]["attempted"] += s_att
                    subject_stats[s_name]["correct"] += s_cor
                    subject_stats[s_name]["wrong"] += max(0, s_att - s_cor)

            all_sessions.append(
                AdminSessionDetail(
                    session_id=s["session_id"],
                    exam_id=s["exam_id"],
                    exam_title=title,
                    mode="simulation",
                    subject="Full Official Paper",
                    language=s["language"] or "gu",
                    status=s["status"].capitalize() if s["status"] else "Completed",
                    score=round(score_val, 2),
                    total_marks=round(tot_m, 2),
                    accuracy_percentage=acc,
                    correct_count=c_cnt,
                    wrong_count=w_cnt,
                    unattempted_count=u_cnt,
                    duration_seconds=dur,
                    started_at=s["started_at"],
                    completed_at=s["submitted_at"]
                )
            )

        # Process Practice Drills
        for p in prac_rows:
            bp = get_blueprint(p["exam_id"])
            title = bp.title if bp else p["exam_id"].replace("_", " ").title()
            subj = p["subject"] or "Topic Drill"
            c_cnt = int(p["correct_count"] or 0)
            w_cnt = int(p["wrong_count"] or 0)
            u_cnt = int(p["unattempted_count"] or 0)
            att = c_cnt + w_cnt
            acc = round((c_cnt / att * 100.0), 1) if att > 0 else 0.0
            sc = float(p["current_score"] or 0.0)
            tot_m = float(p["total_questions"] or 10.0)

            tot_q_solved += att
            tot_correct += c_cnt
            tot_wrong += w_cnt
            scores_list.append(sc)

            if subj not in subject_stats:
                subject_stats[subj] = {"attempted": 0, "correct": 0, "wrong": 0}
            subject_stats[subj]["attempted"] += att
            subject_stats[subj]["correct"] += c_cnt
            subject_stats[subj]["wrong"] += w_cnt

            all_sessions.append(
                AdminSessionDetail(
                    session_id=p["session_id"],
                    exam_id=p["exam_id"],
                    exam_title=title,
                    mode="practice",
                    subject=subj,
                    topic=p["topic"],
                    difficulty=p["difficulty"],
                    language=p["language"] or "gu",
                    status="Completed" if p["status"] == "completed" else "In Progress",
                    score=round(sc, 2),
                    total_marks=round(tot_m, 2),
                    accuracy_percentage=acc,
                    correct_count=c_cnt,
                    wrong_count=w_cnt,
                    unattempted_count=u_cnt,
                    duration_seconds=0,
                    started_at=p["started_at"],
                    completed_at=p["updated_at"]
                )
            )

        # Process Rank Climb
        for rc in rc_rows:
            bp = get_blueprint(rc["exam_id"])
            title = bp.title if bp else rc["exam_id"].replace("_", " ").title()
            c_cnt = int(rc["correct_count"] or 0)
            w_cnt = int(rc["wrong_count"] or 0)
            att = c_cnt + w_cnt
            acc = round((c_cnt / att * 100.0), 1) if att > 0 else 0.0
            tot_m = float(rc["total_questions"] or 10.0)

            tot_q_solved += att
            tot_correct += c_cnt
            tot_wrong += w_cnt

            all_sessions.append(
                AdminSessionDetail(
                    session_id=rc["session_id"],
                    exam_id=rc["exam_id"],
                    exam_title=title,
                    mode="rank_climb",
                    subject="Sarkari Rank Climb",
                    language=rc["language"] or "gu",
                    status=rc["status"].capitalize() if rc["status"] else "Completed",
                    score=float(rc["xp_gained"] or 0.0),
                    total_marks=tot_m,
                    accuracy_percentage=acc,
                    correct_count=c_cnt,
                    wrong_count=w_cnt,
                    unattempted_count=max(0, int(tot_m) - att),
                    duration_seconds=0,
                    started_at=rc["started_at"],
                    completed_at=rc["completed_at"]
                )
            )

        # Sort all sessions descending by start date
        all_sessions.sort(key=lambda x: x.started_at, reverse=True)

        # Build subject mastery list
        subject_mastery: List[AdminSubjectPerformance] = []
        for s_name, s_dat in subject_stats.items():
            att = s_dat["attempted"]
            cor = s_dat["correct"]
            wro = s_dat["wrong"]
            acc = round((cor / att * 100.0), 1) if att > 0 else 0.0
            subject_mastery.append(
                AdminSubjectPerformance(
                    subject=s_name,
                    attempted=att,
                    correct=cor,
                    wrong=wro,
                    accuracy_percentage=acc
                )
            )
        subject_mastery.sort(key=lambda x: x.attempted, reverse=True)

        overall_acc = round((tot_correct / tot_q_solved * 100.0), 1) if tot_q_solved > 0 else 0.0
        avg_score = round(sum(scores_list) / len(scores_list), 2) if scores_list else 0.0
        best_score = round(max(scores_list), 2) if scores_list else 0.0

        target_bp = get_blueprint(u["target_exam"]) if u["target_exam"] else None
        target_title = target_bp.title if target_bp else (u["target_exam"] or "").replace("_", " ").title()

        return AdminCandidateDetailResponse(
            user_id=u["user_id"],
            name=u["name"],
            email=u["email"],
            target_exam=u["target_exam"],
            target_exam_title=target_title,
            preferred_language=u["preferred_language"] or "gu",
            auth_provider=u["auth_provider"] or "local",
            created_at=u["created_at"],
            last_active_at=u["updated_at"],
            total_xp=tot_xp,
            rank_index=r_idx,
            rank_title=rank_title,
            all_time_best_streak=best_streak,
            total_simulations=len(sim_rows),
            total_practice_drills=len(prac_rows),
            total_tests_taken=len(all_sessions),
            total_questions_solved=tot_q_solved,
            total_correct=tot_correct,
            total_wrong=tot_wrong,
            overall_accuracy_percentage=overall_acc,
            total_time_spent_seconds=tot_duration,
            average_score=avg_score,
            best_score=best_score,
            subject_mastery=subject_mastery,
            sessions=all_sessions
        )

    @staticmethod
    async def get_session_inspection(session_id: str) -> AdminSessionInspectionResponse:
        """Inspects full question-by-question breakdown of any simulation, practice, or rank climb test."""
        async with get_db_connection() as db:
            # 1. Check exam_sessions
            cur_sim = await db.execute("""
                SELECT es.session_id, es.user_id, es.exam_id, es.mode, es.status, es.total_questions,
                       es.total_marks, es.started_at, es.submitted_at, es.duration_seconds,
                       es.questions_json, es.answers_json, es.score_summary_json,
                       u.name as user_name, u.email as user_email
                FROM exam_sessions es
                LEFT JOIN users u ON es.user_id = u.user_id
                WHERE es.session_id = ?
            """, (session_id,))
            sim_row = await cur_sim.fetchone()

            if sim_row:
                bp = get_blueprint(sim_row["exam_id"])
                title = bp.title if bp else sim_row["exam_id"].replace("_", " ").title()

                qs = json.loads(sim_row["questions_json"]) if sim_row["questions_json"] else []
                user_ans = json.loads(sim_row["answers_json"]) if sim_row["answers_json"] else {}
                sc_data = json.loads(sim_row["score_summary_json"]) if sim_row["score_summary_json"] else {}

                items: List[AdminSessionQuestionItem] = []
                c_cnt = 0
                w_cnt = 0
                u_cnt = 0

                for idx, q in enumerate(qs, start=1):
                    qid = str(q.get("id") or f"q_{idx}")
                    correct_id = str(q.get("correct_option_id") or "").strip().upper()

                    ans_entry = user_ans.get(qid)
                    if isinstance(ans_entry, dict):
                        sel_id = str(ans_entry.get("selected_option_id") or "").strip().upper()
                        t_spent = int(ans_entry.get("time_spent_seconds", 0) or 0)
                    else:
                        sel_id = str(ans_entry or "").strip().upper()
                        t_spent = 0

                    is_att = bool(sel_id and sel_id != "NONE" and sel_id != "")
                    is_cor = None
                    if is_att:
                        is_cor = (sel_id == correct_id)
                        if is_cor:
                            c_cnt += 1
                        else:
                            w_cnt += 1
                    else:
                        u_cnt += 1

                    opts = q.get("options") or []
                    items.append(
                        AdminSessionQuestionItem(
                            question_id=qid,
                            index=idx,
                            subject=q.get("subject") or "General",
                            topic=q.get("topic") or "General Topic",
                            difficulty=q.get("difficulty") or "medium",
                            question_text=q.get("question_text") or "",
                            options=opts,
                            correct_option_id=correct_id,
                            selected_option_id=sel_id if is_att else None,
                            is_correct=is_cor,
                            is_attempted=is_att,
                            explanation=q.get("explanation") or "",
                            time_spent_seconds=t_spent
                        )
                    )

                raw_score = sc_data.get("marks_obtained", 0.0)
                tot_marks = float(sc_data.get("total_marks", float(sim_row["total_marks"] or 100.0)))
                acc = float(sc_data.get("accuracy_percentage", 0.0) or ((c_cnt / (c_cnt + w_cnt) * 100.0) if (c_cnt + w_cnt) > 0 else 0.0))

                return AdminSessionInspectionResponse(
                    session_id=sim_row["session_id"],
                    user_id=sim_row["user_id"],
                    user_name=sim_row["user_name"] or "Guest Candidate",
                    user_email=sim_row["user_email"] or "guest@practice.portal",
                    exam_id=sim_row["exam_id"],
                    exam_title=title,
                    mode="simulation",
                    status=sim_row["status"].capitalize() if sim_row["status"] else "Completed",
                    total_questions=len(qs),
                    total_marks=tot_marks,
                    score=round(float(raw_score or 0.0), 2),
                    accuracy_percentage=round(acc, 1),
                    correct_count=c_cnt,
                    wrong_count=w_cnt,
                    unattempted_count=u_cnt,
                    started_at=sim_row["started_at"],
                    completed_at=sim_row["submitted_at"],
                    duration_seconds=int(sim_row["duration_seconds"] or 0),
                    questions=items
                )

            # 2. Check practice_sessions
            cur_prac = await db.execute("""
                SELECT ps.session_id, ps.user_id, ps.exam_id, ps.status, ps.total_questions,
                       ps.correct_count, ps.wrong_count, ps.unattempted_count, ps.current_score,
                       ps.questions_json, ps.answers_history_json, ps.started_at, ps.updated_at,
                       u.name as user_name, u.email as user_email
                FROM practice_sessions ps
                LEFT JOIN users u ON ps.user_id = u.user_id
                WHERE ps.session_id = ?
            """, (session_id,))
            prac_row = await cur_prac.fetchone()

            if prac_row:
                bp = get_blueprint(prac_row["exam_id"])
                title = bp.title if bp else prac_row["exam_id"].replace("_", " ").title()

                qs = json.loads(prac_row["questions_json"]) if prac_row["questions_json"] else []
                ans_hist = json.loads(prac_row["answers_history_json"]) if prac_row["answers_history_json"] else []
                ans_map = {str(a.get("question_id")): a for a in ans_hist if isinstance(a, dict)}

                items = []
                for idx, q in enumerate(qs, start=1):
                    qid = str(q.get("id") or f"q_{idx}")
                    correct_id = str(q.get("correct_option_id") or "").strip().upper()
                    ans_entry = ans_map.get(qid, {})
                    sel_id = str(ans_entry.get("selected_option_id") or "").strip().upper()
                    is_att = bool(sel_id and sel_id != "NONE" and sel_id != "")
                    is_cor = bool(ans_entry.get("is_correct")) if is_att else None

                    items.append(
                        AdminSessionQuestionItem(
                            question_id=qid,
                            index=idx,
                            subject=q.get("subject") or "Practice Drill",
                            topic=q.get("topic") or "",
                            difficulty=q.get("difficulty") or "medium",
                            question_text=q.get("question_text") or "",
                            options=q.get("options") or [],
                            correct_option_id=correct_id,
                            selected_option_id=sel_id if is_att else None,
                            is_correct=is_cor,
                            is_attempted=is_att,
                            explanation=q.get("explanation") or "",
                            time_spent_seconds=0
                        )
                    )

                c_cnt = int(prac_row["correct_count"] or 0)
                w_cnt = int(prac_row["wrong_count"] or 0)
                u_cnt = int(prac_row["unattempted_count"] or 0)
                att = c_cnt + w_cnt
                acc = round((c_cnt / att * 100.0), 1) if att > 0 else 0.0

                return AdminSessionInspectionResponse(
                    session_id=prac_row["session_id"],
                    user_id=prac_row["user_id"],
                    user_name=prac_row["user_name"] or "Guest Candidate",
                    user_email=prac_row["user_email"] or "guest@practice.portal",
                    exam_id=prac_row["exam_id"],
                    exam_title=title,
                    mode="practice",
                    status="Completed" if prac_row["status"] == "completed" else "In Progress",
                    total_questions=len(qs),
                    total_marks=float(prac_row["total_questions"] or len(qs)),
                    score=float(prac_row["current_score"] or 0.0),
                    accuracy_percentage=acc,
                    correct_count=c_cnt,
                    wrong_count=w_cnt,
                    unattempted_count=u_cnt,
                    started_at=prac_row["started_at"],
                    completed_at=prac_row["updated_at"],
                    duration_seconds=0,
                    questions=items
                )

        raise ValueError(f"No test simulation or practice session found with ID '{session_id}'.")

    @staticmethod
    async def admin_reset_user_password(user_id: str, new_password: str) -> Dict[str, Any]:
        """Admin override of candidate password with secure PBKDF2 hashing."""
        if not new_password or len(new_password) < 6:
            raise ValueError("Password must be at least 6 characters.")

        pwd_hash, salt = hash_password(new_password)
        now_iso = datetime.now(IST).isoformat()

        async with get_db_connection() as db:
            cur = await db.execute("SELECT user_id, email, name FROM users WHERE user_id = ?", (user_id,))
            u = await cur.fetchone()
            if not u:
                raise ValueError(f"Candidate '{user_id}' not found.")

            await db.execute("""
                UPDATE users
                SET password_hash = ?, salt = ?, updated_at = ?
                WHERE user_id = ?
            """, (pwd_hash, salt, now_iso, user_id))
            await db.commit()

        logger.info(f"[Admin] Password reset by administrator for candidate: {u['email']} ({user_id})")
        return {"user_id": user_id, "email": u["email"], "message": f"Password for {u['name']} updated successfully."}

    @staticmethod
    async def admin_update_target_exam(user_id: str, target_exam: str) -> Dict[str, Any]:
        """Admin reassignment of candidate's target blueprint."""
        clean_exam = (target_exam or "").strip()
        now_iso = datetime.now(IST).isoformat()

        async with get_db_connection() as db:
            cur = await db.execute("SELECT user_id, email, name FROM users WHERE user_id = ?", (user_id,))
            u = await cur.fetchone()
            if not u:
                raise ValueError(f"Candidate '{user_id}' not found.")

            await db.execute("""
                UPDATE users
                SET target_exam = ?, updated_at = ?
                WHERE user_id = ?
            """, (clean_exam, now_iso, user_id))
            await db.commit()

        return {"user_id": user_id, "target_exam": clean_exam, "message": f"Target exam updated to {clean_exam}."}

    @staticmethod
    async def admin_delete_session(session_id: str) -> Dict[str, Any]:
        """Deletes a test session from exam, practice, or rank climb tables."""
        async with get_db_connection() as db:
            await db.execute("DELETE FROM exam_sessions WHERE session_id = ?", (session_id,))
            await db.execute("DELETE FROM practice_sessions WHERE session_id = ?", (session_id,))
            await db.execute("DELETE FROM rank_climb_sessions WHERE session_id = ?", (session_id,))
            await db.commit()

        logger.info(f"[Admin] Deleted session record: {session_id}")
        return {"session_id": session_id, "message": "Session record deleted successfully."}

    @staticmethod
    async def export_candidates_csv() -> str:
        """Generates RFC 4180 CSV export of candidate directory."""
        candidates_data = await AdminService.get_candidates_list(page=1, limit=10000, search=None)

        output = io.StringIO()
        writer = csv.writer(output, quoting=csv.QUOTE_MINIMAL)
        writer.writerow([
            "User ID",
            "Name",
            "Email",
            "Target Exam",
            "Preferred Language",
            "Auth Provider",
            "Total Tests Taken",
            "Questions Solved",
            "Overall Accuracy (%)",
            "Registered Date",
            "Last Active"
        ])

        for c in candidates_data.candidates:
            writer.writerow([
                c.user_id,
                c.name,
                c.email,
                c.target_exam or "General",
                c.preferred_language,
                c.auth_provider,
                c.total_tests_taken,
                c.total_questions_solved,
                f"{c.overall_accuracy_percentage}%",
                c.created_at,
                c.last_active_at or ""
            ])

        return output.getvalue()


admin_service = AdminService()
