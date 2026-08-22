# agent/Admin_Engine/service.py
# Business Logic & Database Aggregations for Feature F13: Admin Dashboard API.

from __future__ import annotations

import os
import json
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, List, Optional

from config.logger import logger
from config.database import get_db_connection
from config.blueprint_store import get_blueprint, load_all_blueprints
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
            db_status = {
                "engine": "Cloud PostgreSQL (Neon/Supabase)" if is_pg else "SQLite 3 (WAL Mode)",
                "database_path": "Cloud Database" if is_pg else DB_PATH,
                "file_size_mb": round(db_size_bytes / (1024 * 1024), 2) if not is_pg else "Cloud Managed",
                "total_users_rows": total_users,
                "total_exam_sessions_rows": total_sim,
                "total_practice_sessions_rows": total_prac,
                "total_token_log_entries": (await (await db.execute("SELECT COUNT(*) as c FROM token_logs")).fetchone())["c"],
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
        """Aggregates attempt counts, scores, and completion rates grouped by exam blueprint."""
        async with get_db_connection() as db:
            cur_sim = await db.execute("""
                SELECT exam_id, 
                       COUNT(*) as total_sim,
                       SUM(CASE WHEN status = 'submitted' THEN 1 ELSE 0 END) as comp_sim,
                       AVG(CASE WHEN status = 'submitted' AND score_summary_json IS NOT NULL THEN 
                            json_extract(score_summary_json, '$.marks_obtained') ELSE NULL END) as avg_score,
                       AVG(CASE WHEN status = 'submitted' AND score_summary_json IS NOT NULL THEN 
                            json_extract(score_summary_json, '$.accuracy_percentage') ELSE NULL END) as avg_acc
                FROM exam_sessions
                GROUP BY exam_id
            """)
            sim_rows = await cur_sim.fetchall()

            cur_prac = await db.execute("""
                SELECT exam_id, 
                       COUNT(*) as total_prac,
                       SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as comp_prac,
                       AVG(current_score) as avg_score,
                       AVG(CASE WHEN (correct_count + wrong_count) > 0 THEN 
                            (CAST(correct_count AS REAL) / (correct_count + wrong_count) * 100.0) ELSE 0.0 END) as avg_acc
                FROM practice_sessions
                GROUP BY exam_id
            """)
            prac_rows = await cur_prac.fetchall()

        exam_map: Dict[str, Dict[str, Any]] = {}

        for r in sim_rows:
            eid = r["exam_id"]
            if eid not in exam_map:
                exam_map[eid] = {"sim_total": 0, "sim_comp": 0, "prac_total": 0, "prac_comp": 0, "scores": [], "accuracies": []}
            exam_map[eid]["sim_total"] = r["total_sim"]
            exam_map[eid]["sim_comp"] = r["comp_sim"]
            if r["avg_score"] is not None:
                exam_map[eid]["scores"].append(r["avg_score"])
            if r["avg_acc"] is not None:
                exam_map[eid]["accuracies"].append(r["avg_acc"])

        for pr in prac_rows:
            eid = pr["exam_id"]
            if eid not in exam_map:
                exam_map[eid] = {"sim_total": 0, "sim_comp": 0, "prac_total": 0, "prac_comp": 0, "scores": [], "accuracies": []}
            exam_map[eid]["prac_total"] = pr["total_prac"]
            exam_map[eid]["prac_comp"] = pr["comp_prac"]
            if pr["avg_score"] is not None:
                exam_map[eid]["scores"].append(pr["avg_score"])
            if pr["avg_acc"] is not None:
                exam_map[eid]["accuracies"].append(pr["avg_acc"])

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
                    SELECT COUNT(*) as cnt,
                           SUM(CASE WHEN score_summary_json IS NOT NULL THEN 
                                json_extract(score_summary_json, '$.attempted_count') ELSE 0 END) as q_cnt,
                           SUM(CASE WHEN score_summary_json IS NOT NULL THEN 
                                json_extract(score_summary_json, '$.correct_count') ELSE 0 END) as c_cnt
                    FROM exam_sessions WHERE user_id = ?
                """, (uid,))
                s_stat = await cur_u_sim.fetchone()

                # Aggregate practice tests
                cur_u_prac = await db.execute("""
                    SELECT COUNT(*) as cnt,
                           SUM(correct_count + wrong_count) as q_cnt,
                           SUM(correct_count) as c_cnt
                    FROM practice_sessions WHERE user_id = ?
                """, (uid,))
                p_stat = await cur_u_prac.fetchone()

                tot_tests = (s_stat["cnt"] or 0) + (p_stat["cnt"] or 0)
                tot_qs = (s_stat["q_cnt"] or 0) + (p_stat["q_cnt"] or 0)
                tot_cor = (s_stat["c_cnt"] or 0) + (p_stat["c_cnt"] or 0)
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
                score_data = json.loads(r["score_summary_json"]) if r["score_summary_json"] else {}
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
                        status=r["status"].capitalize(),
                        score=round(sc, 2),
                        total_marks=tot_m,
                        accuracy_percentage=acc,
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

                att = pr["correct_count"] + pr["wrong_count"]
                acc = round((pr["correct_count"] / att * 100), 1) if att > 0 else 0.0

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
                        score=pr["current_score"],
                        total_marks=float(pr["total_questions"]),
                        accuracy_percentage=acc,
                        started_at=pr["started_at"],
                        submitted_at=pr["updated_at"]
                    )
                )

        # Sort combined feed by started_at desc
        feed.sort(key=lambda x: x.started_at, reverse=True)
        return feed[:limit]


admin_service = AdminService()
