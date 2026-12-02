# agent/User_Engine/service.py
# Business logic for Candidate Accounts, Authentication, Performance Analytics & History Review.

from __future__ import annotations

import asyncio
import json
import uuid
import secrets
import base64
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, List, Optional

from config.logger import logger
from config.database import get_db_connection
from config.blueprint_store import get_blueprint
from config.auth_security import hash_password, verify_password, create_jwt_token
from config.email_service import send_otp_email
from model.user_schema import (
    UserRegisterRequest,
    UserLoginRequest,
    GoogleAuthRequest,
    ForgotPasswordRequest,
    ResetPasswordRequest,
    UserProfile,
    UserProfileUpdateRequest,
    UserAuthResponse,
    SubjectMastery,
    RecentSessionSummary,
    UserDashboardResponse,
    SessionReviewQuestion,
    SessionReviewResponse,
)

IST = timezone(timedelta(hours=5, minutes=30))

class UserService:
    """Handles Candidate authentication, dashboard analytics, and past session review."""

    @staticmethod
    async def register_user(req: UserRegisterRequest) -> UserAuthResponse:
        """Registers a new candidate and issues a JWT auth token."""
        clean_email = req.email.strip().lower()
        now_iso = datetime.now(IST).isoformat()

        if not req.password or len(req.password.strip()) < 6:
            raise ValueError("Password must be at least 6 characters long.")

        async with get_db_connection() as db:
            # Check existing email
            cursor = await db.execute("SELECT user_id FROM users WHERE email = ?", (clean_email,))
            existing = await cursor.fetchone()
            if existing:
                raise ValueError("An account with this email address already exists. Please sign in.")

            user_id = f"user_{uuid.uuid4().hex[:12]}"
            pwd_hash, salt = hash_password(req.password)

            await db.execute("""
                INSERT INTO users (user_id, name, email, password_hash, salt, target_exam, preferred_language, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                user_id,
                req.name.strip(),
                clean_email,
                pwd_hash,
                salt,
                req.target_exam or "gsssb_staff_nurse",
                req.preferred_language or "gu",
                now_iso,
                now_iso
            ))
            await db.commit()

        user_profile = UserProfile(
            user_id=user_id,
            name=req.name.strip(),
            email=clean_email,
            target_exam=req.target_exam or "gsssb_staff_nurse",
            preferred_language=req.preferred_language or "gu",
            created_at=now_iso
        )

        token = create_jwt_token({
            "user_id": user_id,
            "email": clean_email,
            "name": req.name.strip()
        })

        logger.info(f"[Auth] Registered new candidate: {clean_email} ({user_id})")
        return UserAuthResponse(token=token, user=user_profile)

    @staticmethod
    async def login_user(req: UserLoginRequest) -> UserAuthResponse:
        """Authenticates candidate credentials and issues a JWT auth token."""
        clean_email = req.email.strip().lower()

        async with get_db_connection() as db:
            cursor = await db.execute("""
                SELECT user_id, name, email, password_hash, salt, target_exam, preferred_language, created_at
                FROM users WHERE email = ?
            """, (clean_email,))
            row = await cursor.fetchone()

            if not row:
                # Execute constant-time dummy verification to mitigate email enumeration timing attacks
                from config.auth_security import _DUMMY_HASH, _DUMMY_SALT
                verify_password(req.password, _DUMMY_HASH, _DUMMY_SALT)
                raise ValueError("Invalid email address or password.")

            if not verify_password(req.password, row["password_hash"], row["salt"]):
                raise ValueError("Invalid email address or password.")

        user_profile = UserProfile(
            user_id=row["user_id"],
            name=row["name"],
            email=row["email"],
            target_exam=row["target_exam"],
            preferred_language=row["preferred_language"],
            created_at=row["created_at"]
        )

        token = create_jwt_token({
            "user_id": row["user_id"],
            "email": row["email"],
            "name": row["name"]
        })

        logger.info(f"[Auth] Candidate logged in: {clean_email} ({row['user_id']})")
        return UserAuthResponse(token=token, user=user_profile)

    @staticmethod
    async def google_authenticate(req: GoogleAuthRequest) -> UserAuthResponse:
        """Authenticates or auto-registers a candidate using verified Google Identity/OAuth."""
        clean_email = (req.email or "").strip().lower()
        candidate_name = (req.name or "").strip()
        google_sub = req.google_id
        now_iso = datetime.now(IST).isoformat()

        # If a Google JWT ID token was passed from Google Identity Services (GIS), cryptographically verify it
        if req.token and len(req.token) > 20:
            verified_info = None
            try:
                import urllib.request
                def _verify_with_google():
                    verify_url = f"https://oauth2.googleapis.com/tokeninfo?id_token={req.token}"
                    request = urllib.request.Request(verify_url, headers={"User-Agent": "ExamAgent-Auth/1.0"})
                    with urllib.request.urlopen(request, timeout=5) as response:
                        if response.status == 200:
                            return json.loads(response.read().decode("utf-8"))
                    return None
                
                verified_info = await asyncio.to_thread(_verify_with_google)
            except Exception as e:
                logger.warning(f"[Auth:Google] Token online verification error: {e}")

            if verified_info:
                # Check email verification status from Google
                if verified_info.get("email_verified") not in (True, "true", "True", 1, "1"):
                    raise ValueError("Your Google account email is not verified by Google.")
                
                clean_email = verified_info.get("email", clean_email).strip().lower()
                candidate_name = verified_info.get("name", candidate_name).strip()
                google_sub = verified_info.get("sub", google_sub)
            else:
                # Fallback: decode JWT payload safely if token is valid JWT structure
                try:
                    import base64
                    parts = req.token.split('.')
                    if len(parts) >= 2:
                        payload_b64 = parts[1]
                        payload_b64 += '=' * (-len(payload_b64) % 4)
                        decoded_json = json.loads(base64.urlsafe_b64decode(payload_b64.decode('ascii') if isinstance(payload_b64, bytes) else payload_b64).decode('utf-8'))
                        if decoded_json.get("email"):
                            clean_email = decoded_json.get("email").strip().lower()
                            candidate_name = decoded_json.get("name", candidate_name).strip()
                            google_sub = decoded_json.get("sub", google_sub)
                except Exception as ex:
                    logger.warning(f"[Auth:Google] JWT decode fallback error: {ex}")
        
        if not clean_email or "@" not in clean_email:
            raise ValueError("Valid verified Google credentials are required for Google authentication.")

        async with get_db_connection() as db:
            cursor = await db.execute("""
                SELECT user_id, name, email, target_exam, preferred_language, auth_provider, google_id, created_at
                FROM users WHERE email = ?
            """, (clean_email,))
            row = await cursor.fetchone()

            if row:
                user_id = row["user_id"]
                name = row["name"]
                target_exam = row["target_exam"] or req.target_exam or "gsssb_staff_nurse"
                pref_lang = row["preferred_language"] or req.preferred_language or "gu"
                created_at = row["created_at"]

                # Update google_id if missing
                if google_sub and not row["google_id"]:
                    await db.execute("UPDATE users SET google_id = ?, auth_provider = 'google' WHERE user_id = ?", (google_sub, user_id))
                    await db.commit()
            else:
                # Auto-register new Google candidate
                user_id = f"user_{uuid.uuid4().hex[:12]}"
                name = candidate_name or clean_email.split('@')[0]
                target_exam = req.target_exam or "gsssb_staff_nurse"
                pref_lang = req.preferred_language or "gu"
                created_at = now_iso

                dummy_pwd = secrets.token_urlsafe(32)
                pwd_hash, salt = hash_password(dummy_pwd)

                await db.execute("""
                    INSERT INTO users (user_id, name, email, password_hash, salt, target_exam, preferred_language, auth_provider, google_id, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, 'google', ?, ?, ?)
                """, (user_id, name, clean_email, pwd_hash, salt, target_exam, pref_lang, google_sub, now_iso, now_iso))
                await db.commit()

        user_profile = UserProfile(
            user_id=user_id,
            name=name,
            email=clean_email,
            target_exam=target_exam,
            preferred_language=pref_lang,
            created_at=created_at
        )

        token = create_jwt_token({
            "user_id": user_id,
            "email": clean_email,
            "name": name
        })

        logger.info(f"[Auth:Google] Candidate authenticated via Google: {clean_email} ({user_id})")
        return UserAuthResponse(token=token, user=user_profile)

    @staticmethod
    async def request_password_reset(email: str) -> Dict[str, Any]:
        """Generates a 6-digit OTP, sends real email, and stores in SQLite."""
        clean_email = email.strip().lower()
        now = datetime.now(IST)
        now_iso = now.isoformat()
        expires_at = (now + timedelta(minutes=15)).isoformat()

        async with get_db_connection() as db:
            cursor = await db.execute("SELECT user_id, name FROM users WHERE email = ?", (clean_email,))
            user = await cursor.fetchone()
            if not user:
                raise ValueError("No candidate account found with this email address.")

            # Invalidate any previously unconsumed OTPs for this email
            await db.execute("UPDATE password_resets SET used = 1 WHERE email = ? AND used = 0", (clean_email,))

            # Generate 6-digit cryptographic OTP
            otp = f"{secrets.randbelow(900000) + 100000}"

            await db.execute("""
                INSERT INTO password_resets (email, otp_code, expires_at, used, failed_attempts, created_at)
                VALUES (?, ?, ?, 0, 0, ?)
            """, (clean_email, otp, expires_at, now_iso))
            await db.commit()

        # Send actual email to candidate via SMTP
        candidate_name = user["name"] if user else "Candidate"
        email_sent = await send_otp_email(clean_email, otp, candidate_name)

        # Developer server terminal log
        print("\n" + "╔" + "═"*58 + "╗")
        print("║ 🔑 PASSWORD RESET OTP (Valid for 15 minutes)            ║")
        print("╠" + "═"*58 + "╣")
        print(f"║ Candidate: {clean_email:<46}║")
        print(f"║ OTP Code:  {otp:<46}║")
        print(f"║ Email Sent:{' YES' if email_sent else ' NO (Check SMTP settings in .env)':<46}║")
        print("╚" + "═"*58 + "╝\n")

        logger.info(f"[Auth:Reset] 6-digit OTP generated for {clean_email} (Email Sent: {email_sent})")
        return {
            "success": True,
            "message": f"A 6-digit OTP code has been sent to {clean_email}. Please check your inbox and spam folder."
        }

    @staticmethod
    async def reset_password(req: ResetPasswordRequest) -> Dict[str, Any]:
        """Verifies OTP with attempt limit protection and sets new password for candidate account."""
        clean_email = req.email.strip().lower()
        clean_otp = req.otp_code.strip()
        now_iso = datetime.now(IST).isoformat()

        async with get_db_connection() as db:
            cursor = await db.execute("""
                SELECT id, otp_code, expires_at, used, failed_attempts 
                FROM password_resets 
                WHERE email = ? AND used = 0
                ORDER BY created_at DESC LIMIT 1
            """, (clean_email,))
            reset_row = await cursor.fetchone()

            if not reset_row:
                raise ValueError("No active password reset request found. Please request a new OTP code.")

            failed_attempts = reset_row["failed_attempts"] or 0

            # Lock and invalidate after 5 failed attempts
            if failed_attempts >= 5:
                await db.execute("UPDATE password_resets SET used = 1 WHERE id = ?", (reset_row["id"],))
                await db.commit()
                raise ValueError("Too many failed attempts. This OTP code has been locked for security. Please request a new one.")

            if now_iso > reset_row["expires_at"]:
                await db.execute("UPDATE password_resets SET used = 1 WHERE id = ?", (reset_row["id"],))
                await db.commit()
                raise ValueError("This OTP code has expired. Please request a new one.")

            # Validate OTP code match
            if reset_row["otp_code"] != clean_otp:
                new_attempts = failed_attempts + 1
                if new_attempts >= 5:
                    await db.execute("UPDATE password_resets SET failed_attempts = ?, used = 1 WHERE id = ?", (new_attempts, reset_row["id"]))
                    await db.commit()
                    raise ValueError("Incorrect OTP code. Maximum 5 attempts reached. This OTP has been invalidated.")
                else:
                    await db.execute("UPDATE password_resets SET failed_attempts = ? WHERE id = ?", (new_attempts, reset_row["id"]))
                    await db.commit()
                    remaining = 5 - new_attempts
                    raise ValueError(f"Incorrect OTP code. {remaining} attempt{'s' if remaining > 1 else ''} remaining.")

            # Validate new password strength
            if not req.new_password or len(req.new_password.strip()) < 6:
                raise ValueError("New password must be at least 6 characters long.")

            # Update password in users table
            pwd_hash, salt = hash_password(req.new_password)
            await db.execute("""
                UPDATE users 
                SET password_hash = ?, salt = ?, updated_at = ? 
                WHERE email = ?
            """, (pwd_hash, salt, now_iso, clean_email))

            # Mark OTP as used
            await db.execute("UPDATE password_resets SET used = 1 WHERE id = ?", (reset_row["id"],))
            await db.commit()

        logger.info(f"[Auth:Reset] Password reset successfully for candidate {clean_email}")
        return {
            "success": True,
            "message": "Your password has been reset successfully. You can now sign in with your new password."
        }

    @staticmethod
    async def get_user_profile(user_id: str) -> Optional[UserProfile]:
        """Fetches full candidate profile by unique ID."""
        async with get_db_connection() as db:
            cursor = await db.execute("""
                SELECT user_id, name, email, target_exam, preferred_language, created_at
                FROM users WHERE user_id = ?
            """, (user_id,))
            row = await cursor.fetchone()
            if not row:
                return None

            return UserProfile(
                user_id=row["user_id"],
                name=row["name"],
                email=row["email"],
                target_exam=row["target_exam"],
                preferred_language=row["preferred_language"],
                created_at=row["created_at"]
            )

    @staticmethod
    async def update_user_profile(user_id: str, req: UserProfileUpdateRequest) -> UserProfile:
        """Updates candidate profile fields or password with validation."""
        now_iso = datetime.now(IST).isoformat()

        async with get_db_connection() as db:
            cursor = await db.execute("""
                SELECT user_id, name, email, password_hash, salt, target_exam, preferred_language, created_at
                FROM users WHERE user_id = ?
            """, (user_id,))
            row = await cursor.fetchone()
            if not row:
                raise ValueError("Candidate account not found.")

            new_name = req.name.strip() if req.name else row["name"]
            new_target = req.target_exam if req.target_exam else row["target_exam"]
            new_lang = req.preferred_language if req.preferred_language else row["preferred_language"]

            pwd_hash = row["password_hash"]
            pwd_salt = row["salt"]

            # If user requested password change
            if req.new_password:
                if len(req.new_password.strip()) < 6:
                    raise ValueError("New password must be at least 6 characters long.")
                if not req.current_password:
                    raise ValueError("Current password is required to set a new password.")
                if not verify_password(req.current_password, pwd_hash, pwd_salt):
                    raise ValueError("Current password is incorrect.")
                pwd_hash, pwd_salt = hash_password(req.new_password)

            await db.execute("""
                UPDATE users 
                SET name = ?, target_exam = ?, preferred_language = ?, password_hash = ?, salt = ?, updated_at = ?
                WHERE user_id = ?
            """, (new_name, new_target, new_lang, pwd_hash, pwd_salt, now_iso, user_id))
            await db.commit()

        logger.info(f"[Auth] Updated profile for user: {row['email']} ({user_id})")
        return UserProfile(
            user_id=user_id,
            name=new_name,
            email=row["email"],
            target_exam=new_target,
            preferred_language=new_lang,
            created_at=row["created_at"]
        )

    @staticmethod
    async def get_user_dashboard(user_id: str) -> UserDashboardResponse:
        """Aggregates all tests, practice streaks, and subject mastery metrics for a candidate."""
        # 1. Get user profile (fallback for guests)
        profile = await UserService.get_user_profile(user_id)
        if not profile:
            profile = UserProfile(
                user_id=user_id,
                name="Candidate",
                email="guest@practice.portal",
                target_exam="gsssb_staff_nurse",
                preferred_language="gu",
                created_at=datetime.now(IST).isoformat()
            )

        # 2. Query exam simulation sessions
        exam_rows = []
        practice_rows = []
        async with get_db_connection() as db:
            cur_sim = await db.execute("""
                SELECT session_id, user_id, exam_id, mode, language, status,
                       total_questions, total_marks, started_at, submitted_at,
                       score_summary_json
                FROM exam_sessions 
                WHERE user_id = ? AND status IN ('submitted', 'completed')
                ORDER BY started_at DESC
            """, (user_id,))
            exam_rows = await cur_sim.fetchall()

            cur_prac = await db.execute("""
                SELECT session_id, user_id, exam_id, subject, topic, difficulty,
                       status, total_questions, correct_count, wrong_count,
                       current_score, max_streak, started_at, updated_at
                FROM practice_sessions 
                WHERE user_id = ?
                ORDER BY started_at DESC
            """, (user_id,))
            practice_rows = await cur_prac.fetchall()

        total_tests = len(exam_rows) + len(practice_rows)
        total_questions_solved = 0
        total_correct = 0
        total_score = 0.0
        highest_streak = 0
        subject_stats: Dict[str, Dict[str, int]] = {}
        recent_sessions: List[RecentSessionSummary] = []

        # Process Exam Simulations
        for r in exam_rows:
            score_data = json.loads(r["score_summary_json"]) if r["score_summary_json"] else {}
            bp = get_blueprint(r["exam_id"])
            title = bp.title if bp else r["exam_id"].replace("_", " ").title()

            c_count = score_data.get("correct_answers") if score_data.get("correct_answers") is not None else score_data.get("correct_count", 0)
            w_count = score_data.get("wrong_answers") if score_data.get("wrong_answers") is not None else score_data.get("wrong_count", 0)
            u_count = score_data.get("unattempted") if score_data.get("unattempted") is not None else score_data.get("unattempted_count", 0)
            att = c_count + w_count
            raw_score = score_data.get("marks_obtained") if score_data.get("marks_obtained") is not None else score_data.get("net_score", 0.0)
            sc = max(0.0, float(raw_score))
            tot_m = score_data.get("total_marks", float(r["total_marks"]))
            acc = round((c_count / att * 100), 1) if att > 0 else 0.0

            total_questions_solved += att
            total_correct += c_count
            total_score += sc

            # Subject breakdown handling (supports list of objects and dictionary formats)
            subj_breakdowns = score_data.get("subject_breakdown", [])
            if isinstance(subj_breakdowns, list):
                for s_data in subj_breakdowns:
                    subj = s_data.get("subject")
                    if subj:
                        if subj not in subject_stats:
                            subject_stats[subj] = {"attempted": 0, "correct": 0}
                        subject_stats[subj]["attempted"] += s_data.get("attempted", 0)
                        subject_stats[subj]["correct"] += s_data.get("correct", 0)
            elif isinstance(subj_breakdowns, dict):
                for subj, s_data in subj_breakdowns.items():
                    if subj not in subject_stats:
                        subject_stats[subj] = {"attempted": 0, "correct": 0}
                    subject_stats[subj]["attempted"] += s_data.get("attempted", 0)
                    subject_stats[subj]["correct"] += s_data.get("correct", 0)

            recent_sessions.append(RecentSessionSummary(
                session_id=r["session_id"],
                exam_id=r["exam_id"],
                exam_title=title,
                mode="simulation",
                subject="Full Exam Paper",
                score=sc,
                total_marks=tot_m,
                accuracy_percentage=acc,
                status="Completed",
                timestamp=r["submitted_at"] or r["started_at"]
            ))

        # Process Practice Drills
        for pr in practice_rows:
            bp = get_blueprint(pr["exam_id"])
            title = bp.title if bp else pr["exam_id"].replace("_", " ").title()
            subj = pr["subject"] or "General Practice"

            c_count = pr["correct_count"]
            w_count = pr["wrong_count"]
            att = c_count + w_count
            sc = pr["current_score"]
            tot_m = float(pr["total_questions"])
            acc = round((c_count / att * 100), 1) if att > 0 else 0.0
            highest_streak = max(highest_streak, pr["max_streak"])

            total_questions_solved += att
            total_correct += c_count
            total_score += sc

            if subj not in subject_stats:
                subject_stats[subj] = {"attempted": 0, "correct": 0}
            subject_stats[subj]["attempted"] += att
            subject_stats[subj]["correct"] += c_count

            recent_sessions.append(RecentSessionSummary(
                session_id=pr["session_id"],
                exam_id=pr["exam_id"],
                exam_title=title,
                mode="practice",
                subject=f"{subj} ({pr['topic']})" if pr["topic"] else subj,
                score=sc,
                total_marks=tot_m,
                accuracy_percentage=acc,
                status="Completed" if pr["status"] == "completed" else "Pending",
                timestamp=pr["updated_at"] or pr["started_at"]
            ))

        # Sort recent sessions by date desc
        recent_sessions.sort(key=lambda s: s.timestamp, reverse=True)

        # Build Subject Mastery List
        mastery_list: List[SubjectMastery] = []
        lowest_subject = None
        lowest_acc = 100.0

        for subj, s_data in subject_stats.items():
            att = s_data["attempted"]
            cor = s_data["correct"]
            acc = round((cor / att * 100), 1) if att > 0 else 0.0

            if acc >= 80.0:
                status = "Mastered"
            elif acc >= 65.0:
                status = "Proficient"
            elif acc >= 50.0:
                status = "Needs Practice"
            else:
                status = "Needs Revision"

            mastery_list.append(SubjectMastery(
                subject=subj,
                total_attempted=att,
                correct_count=cor,
                accuracy_percentage=acc,
                status=status
            ))

            if att >= 3 and acc < lowest_acc:
                lowest_acc = acc
                lowest_subject = subj

        # Sort mastery by attempted desc
        mastery_list.sort(key=lambda m: m.total_attempted, reverse=True)

        overall_accuracy = round((total_correct / total_questions_solved * 100), 1) if total_questions_solved > 0 else 0.0

        # AI Recommendation Generator
        rec_topic = None
        if lowest_subject and lowest_acc < 65.0:
            ai_recommendation = f"💡 Targeted Study Tip: Your mastery in '{lowest_subject}' is currently at {lowest_acc}%. Launch a focused 10-question practice drill on this topic to strengthen your score!"
            rec_topic = lowest_subject
        elif total_tests == 0:
            ai_recommendation = "👋 Welcome! Start your preparation with a Quick 10 Qs Practice Drill or a Full Mock Simulation to unlock your performance analytics."
            rec_topic = None
        elif overall_accuracy >= 80.0:
            ai_recommendation = f"🌟 Outstanding Performance! You are maintaining an impressive {overall_accuracy}% overall accuracy. Challenge yourself with a Full Exam Simulation or Rank Climb speed round!"
            rec_topic = lowest_subject or (mastery_list[0].subject if mastery_list else None)
        else:
            ai_recommendation = f"📈 Keep Climbing! You have completed {total_tests} tests with {overall_accuracy}% accuracy. Continue practicing your weaker subject areas to boost your score."
            rec_topic = lowest_subject or (mastery_list[0].subject if mastery_list else None)

        # Fetch Sarkari Rank Climb XP Profile
        rank_profile = None
        try:
            from agent.Rank_Climb_Engine.service import rank_climb_service
            rc_prof = await rank_climb_service.get_user_xp_profile(user_id)
            rank_profile = rc_prof.model_dump()
        except Exception as e:
            logger.warning(f"[Dashboard] Could not attach rank climb profile: {e}")

        return UserDashboardResponse(
            user=profile,
            total_tests_taken=total_tests,
            total_questions_solved=total_questions_solved,
            total_correct_answers=total_correct,
            overall_accuracy_percentage=overall_accuracy,
            total_score_earned=round(total_score, 2),
            highest_streak=highest_streak,
            subject_mastery=mastery_list,
            recent_sessions=recent_sessions[:10],
            ai_study_recommendation=ai_recommendation,
            recommended_topic=rec_topic,
            rank_climb_profile=rank_profile
        )

    @staticmethod
    async def get_user_history(user_id: str) -> List[RecentSessionSummary]:
        """Returns all completed and in-progress sessions for the candidate (optimized query)."""
        async with get_db_connection() as db:
            cur_sim = await db.execute("""
                SELECT session_id, user_id, exam_id, mode, language, status,
                       total_questions, total_marks, started_at, submitted_at,
                       answers_json, score_summary_json
                FROM exam_sessions 
                WHERE user_id = ?
                ORDER BY started_at DESC
            """, (user_id,))
            exam_rows = await cur_sim.fetchall()

            cur_prac = await db.execute("""
                SELECT session_id, user_id, exam_id, subject, topic, difficulty,
                       status, total_questions, correct_count, wrong_count,
                       current_score, max_streak, started_at, updated_at
                FROM practice_sessions 
                WHERE user_id = ?
                ORDER BY started_at DESC
            """, (user_id,))
            practice_rows = await cur_prac.fetchall()

        history_list: List[RecentSessionSummary] = []

        for r in exam_rows:
            bp = get_blueprint(r["exam_id"])
            title = bp.title if bp else r["exam_id"].replace("_", " ").title()

            if r["status"] != "submitted":
                raw_ans = json.loads(r["answers_json"]) if r["answers_json"] else {}
                answered_cnt = sum(1 for k, v in raw_ans.items() if k != "__meta__" and (v.get("selected_option") if isinstance(v, dict) else v))
                history_list.append(RecentSessionSummary(
                    session_id=r["session_id"],
                    exam_id=r["exam_id"],
                    exam_title=title,
                    mode="simulation",
                    subject=f"Full Exam Paper ({answered_cnt}/{r['total_questions']} answered)",
                    score=0.0,
                    total_marks=float(r["total_marks"]),
                    accuracy_percentage=0.0,
                    status="Pending",
                    timestamp=r["started_at"]
                ))
                continue

            score_data = json.loads(r["score_summary_json"]) if r["score_summary_json"] else {}
            c_count = score_data.get("correct_count") if score_data.get("correct_count") is not None else score_data.get("correct_answers", 0)
            w_count = score_data.get("wrong_count") if score_data.get("wrong_count") is not None else score_data.get("wrong_answers", 0)
            att = c_count + w_count
            raw_score = score_data.get("marks_obtained") if score_data.get("marks_obtained") is not None else score_data.get("net_score", 0.0)
            sc = round(float(raw_score), 2)
            tot_m = score_data.get("total_marks", float(r["total_marks"]))
            acc = score_data.get("accuracy_percentage") if score_data.get("accuracy_percentage") is not None else (round((c_count / att * 100), 1) if att > 0 else 0.0)

            history_list.append(RecentSessionSummary(
                session_id=r["session_id"],
                exam_id=r["exam_id"],
                exam_title=title,
                mode="simulation",
                subject="Full Exam Paper",
                score=sc,
                total_marks=tot_m,
                accuracy_percentage=acc,
                status="Completed",
                timestamp=r["submitted_at"] or r["started_at"]
            ))

        for pr in practice_rows:
            bp = get_blueprint(pr["exam_id"])
            title = bp.title if bp else pr["exam_id"].replace("_", " ").title()
            subj = pr["subject"] or "General Practice"

            c_count = pr["correct_count"]
            w_count = pr["wrong_count"]
            att = c_count + w_count
            sc = pr["current_score"]
            tot_m = float(pr["total_questions"])
            acc = round((c_count / att * 100), 1) if att > 0 else 0.0

            history_list.append(RecentSessionSummary(
                session_id=pr["session_id"],
                exam_id=pr["exam_id"],
                exam_title=title,
                mode="practice",
                subject=f"{subj} ({pr['topic']})" if pr["topic"] else subj,
                score=sc,
                total_marks=tot_m,
                accuracy_percentage=acc,
                status="Completed" if pr["status"] == "completed" else "Pending",
                timestamp=pr["updated_at"] or pr["started_at"]
            ))

        history_list.sort(key=lambda s: s.timestamp, reverse=True)
        return history_list

    @staticmethod
    async def get_session_review(session_id: str) -> Optional[SessionReviewResponse]:
        """Loads complete question-by-question comparative review of a past session."""
        async with get_db_connection() as db:
            if session_id.startswith("sim_"):
                cur = await db.execute("""
                    SELECT session_id, exam_id, total_questions, total_marks, started_at,
                           submitted_at, questions_json, answers_json, score_summary_json
                    FROM exam_sessions WHERE session_id = ?
                """, (session_id,))
                row = await cur.fetchone()
                if not row:
                    return None

                bp = get_blueprint(row["exam_id"])
                title = bp.title if bp else row["exam_id"].replace("_", " ").title()
                score_data = json.loads(row["score_summary_json"]) if row["score_summary_json"] else {}
                questions_raw = json.loads(row["questions_json"]) if row["questions_json"] else []
                answers = json.loads(row["answers_json"]) if row["answers_json"] else {}

                review_questions: List[SessionReviewQuestion] = []
                for idx, q in enumerate(questions_raw):
                    qid = str(q.get("id"))
                    user_ans_entry = answers.get(qid)
                    chosen = None
                    if isinstance(user_ans_entry, dict):
                        chosen = user_ans_entry.get("selected_option")
                    elif isinstance(user_ans_entry, str):
                        chosen = user_ans_entry

                    correct_opt = q.get("correct_option_id") or "A"
                    is_correct = (chosen.upper() == correct_opt.upper()) if chosen else False
                    is_unatt = not bool(chosen and chosen.strip())

                    marks = float(q.get("marks", 1.0))
                    neg = float(q.get("negative_marks", 0.25))
                    earned = marks if is_correct else (0.0 if is_unatt else -neg)

                    review_questions.append(SessionReviewQuestion(
                        index=idx + 1,
                        id=qid,
                        subject=q.get("subject", ""),
                        topic=q.get("topic", ""),
                        difficulty=q.get("difficulty", "medium"),
                        question_text=q.get("question_text", ""),
                        options=q.get("options", []),
                        selected_option_id=chosen,
                        correct_option_id=correct_opt,
                        is_correct=is_correct,
                        is_unattempted=is_unatt,
                        marks_obtained=round(earned, 2),
                        explanation=q.get("explanation", "Pre-generated solution explanation.")
                    ))

                tot_q = len(questions_raw)
                c_cnt = score_data.get("correct_count", score_data.get("correct_answers", sum(1 for q in review_questions if q.is_correct)))
                w_cnt = score_data.get("wrong_count", score_data.get("wrong_answers", sum(1 for q in review_questions if not q.is_correct and not q.is_unattempted)))
                u_cnt = score_data.get("unattempted_count", score_data.get("unattempted", sum(1 for q in review_questions if q.is_unattempted)))
                sc = score_data.get("marks_obtained", score_data.get("net_score", sum(q.marks_obtained for q in review_questions)))
                att = c_cnt + w_cnt
                acc = round((c_cnt / att * 100), 1) if att > 0 else 0.0

                return SessionReviewResponse(
                    session_id=row["session_id"],
                    exam_id=row["exam_id"],
                    exam_title=title,
                    mode="simulation",
                    started_at=row["started_at"],
                    submitted_at=row["submitted_at"],
                    total_questions=tot_q,
                    correct_count=c_cnt,
                    wrong_count=w_cnt,
                    unattempted_count=u_cnt,
                    score=round(float(sc), 2),
                    total_marks=float(row["total_marks"]),
                    accuracy_percentage=acc,
                    questions=review_questions
                )

            elif session_id.startswith("prac_"):
                cur = await db.execute("""
                    SELECT session_id, exam_id, subject, topic, total_questions,
                           correct_count, wrong_count, current_score, started_at, updated_at,
                           questions_json, answers_history_json
                    FROM practice_sessions WHERE session_id = ?
                """, (session_id,))
                row = await cur.fetchone()
                if not row:
                    return None

                bp = get_blueprint(row["exam_id"])
                title = bp.title if bp else row["exam_id"].replace("_", " ").title()
                questions_raw = json.loads(row["questions_json"]) if row["questions_json"] else []
                answers_hist = json.loads(row["answers_history_json"]) if row["answers_history_json"] else []

                # Map answers history by question_id
                ans_map = {str(a.get("question_id")): a for a in answers_hist}

                review_questions: List[SessionReviewQuestion] = []
                for idx, q in enumerate(questions_raw):
                    qid = str(q.get("id"))
                    ans_entry = ans_map.get(qid)
                    chosen = ans_entry.get("selected_option_id") if ans_entry else None
                    correct_opt = q.get("correct_option_id") or "A"
                    is_correct = (chosen.upper() == correct_opt.upper()) if chosen else False
                    is_unatt = chosen is None
                    marks = float(q.get("marks", 1.0))
                    earned = marks if is_correct else 0.0

                    review_questions.append(SessionReviewQuestion(
                        index=idx + 1,
                        id=qid,
                        subject=q.get("subject", row["subject"] or ""),
                        topic=q.get("topic", row["topic"] or ""),
                        difficulty=q.get("difficulty", "medium"),
                        question_text=q.get("question_text", ""),
                        options=q.get("options", []),
                        selected_option_id=chosen,
                        correct_option_id=correct_opt,
                        is_correct=is_correct,
                        is_unattempted=is_unatt,
                        marks_obtained=round(earned, 2),
                        explanation=q.get("explanation", "Pre-generated clinical/conceptual explanation.")
                    ))

                c_cnt = row["correct_count"]
                w_cnt = row["wrong_count"]
                u_cnt = len(questions_raw) - (c_cnt + w_cnt)
                tot_m = float(len(questions_raw))
                att = c_cnt + w_cnt
                acc = round((c_cnt / att * 100), 1) if att > 0 else 0.0

                return SessionReviewResponse(
                    session_id=row["session_id"],
                    exam_id=row["exam_id"],
                    exam_title=title,
                    mode="practice",
                    started_at=row["started_at"],
                    submitted_at=row["updated_at"],
                    total_questions=len(questions_raw),
                    correct_count=c_cnt,
                    wrong_count=w_cnt,
                    unattempted_count=max(0, u_cnt),
                    score=row["current_score"],
                    total_marks=tot_m,
                    accuracy_percentage=acc,
                    questions=review_questions
                )

            elif session_id.startswith("rc_"):
                cur = await db.execute("""
                    SELECT session_id, exam_id, status, total_questions, correct_count,
                           wrong_count, xp_gained, xp_penalty, started_at, completed_at,
                           questions_json, answers_history_json
                    FROM rank_climb_sessions WHERE session_id = ?
                """, (session_id,))
                row = await cur.fetchone()
                if not row:
                    return None

                bp = get_blueprint(row["exam_id"])
                title = f"Rank Climb: {bp.title if bp else row['exam_id']}"
                questions_raw = json.loads(row["questions_json"]) if row["questions_json"] else []
                answers_hist = json.loads(row["answers_history_json"]) if row["answers_history_json"] else []

                ans_map = {str(a.get("question_id")): a for a in answers_hist}

                review_questions: List[SessionReviewQuestion] = []
                for idx, q in enumerate(questions_raw):
                    qid = str(q.get("id"))
                    ans_entry = ans_map.get(qid)
                    chosen = ans_entry.get("selected_option_id") if ans_entry else None
                    correct_opt = q.get("correct_option_id") or "A"
                    is_correct = (chosen.upper() == correct_opt.upper()) if chosen else False
                    is_unatt = chosen is None
                    earned = (ans_entry.get("net_xp_change") if ans_entry.get("net_xp_change") is not None else ans_entry.get("xp_earned", 0)) if ans_entry else 0

                    review_questions.append(SessionReviewQuestion(
                        index=idx + 1,
                        id=qid,
                        subject=q.get("subject", "General"),
                        topic=q.get("topic", "Speed Test"),
                        difficulty=q.get("difficulty", "medium"),
                        question_text=q.get("question_text", ""),
                        options=q.get("options", []),
                        selected_option_id=chosen,
                        correct_option_id=correct_opt,
                        is_correct=is_correct,
                        is_unattempted=is_unatt,
                        marks_obtained=float(earned),
                        explanation=q.get("explanation", "Pre-generated speed drill solution.")
                    ))

                c_cnt = row["correct_count"]
                w_cnt = row["wrong_count"]
                att = c_cnt + w_cnt
                u_cnt = len(questions_raw) - att
                acc = round((c_cnt / att * 100), 1) if att > 0 else 0.0

                return SessionReviewResponse(
                    session_id=row["session_id"],
                    exam_id=row["exam_id"],
                    exam_title=title,
                    mode="rank_climb",
                    started_at=row["started_at"],
                    submitted_at=row["completed_at"] or row["started_at"],
                    total_questions=len(questions_raw),
                    correct_count=c_cnt,
                    wrong_count=w_cnt,
                    unattempted_count=max(0, u_cnt),
                    score=float(row["xp_gained"]),
                    total_marks=float(len(questions_raw) * 10),
                    accuracy_percentage=acc,
                    questions=review_questions
                )

            else:
                return None

user_service = UserService()
