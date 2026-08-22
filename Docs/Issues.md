# 🛠️ Senior AIML Engineer — Backend Code Review & Feature Roadmap

---

## 🔍 PART 1: BUGS & ISSUES FOUND

### 🔴 CRITICAL BUGS (Must Fix)

---

#### BUG #1 — JWT Secret Has a Hardcoded Fallback Default (Security Breach)
**File:** `config/auth_security.py` → Line 16
```python
JWT_SECRET = os.getenv("JWT_SECRET", "gujarat_exam_agent_secure_secret_key_2026_aiml")
```
**Problem:** If the `.env` file doesn't have `JWT_SECRET` set, Python falls back to this public, easily guessable default string. Any attacker who reads your source code (or GitHub) can forge valid JWT tokens and impersonate any user.

**Solution:** Add startup crash if the secret is missing:
- In `lifespan()`, check if `JWT_SECRET` is the default value → raise a hard startup error.
- Force a strong unique 64+ character secret in `.env`.

---

#### BUG #2 — Google OAuth Token NOT Verified (Critical Auth Bypass)
**File:** `agent/User_Engine/service.py` → Lines 134–147
```python
if req.token and "." in req.token:
    try:
        parts = req.token.split(".")
        payload_json = base64.urlsafe_b64decode(...)
```
**Problem:** The Google ID token is decoded and trusted WITHOUT signature verification against Google's public keys. Any attacker can manually construct a Base64-encoded JWT with any email and `google_id` and auto-register/login as that user. This is a complete authentication bypass.

**Solution:** Use `google-auth` library → `id_token.verify_oauth2_token(token, Request(), CLIENT_ID)` to verify the token signature against Google's servers before trusting any payload values.

---

#### BUG #3 — Dashboard Performance: Full Recompute on Every `/history` Call
**File:** `agent/User_Engine/service.py` → Lines 537–541
```python
async def get_user_history(user_id: str) -> List[RecentSessionSummary]:
    dash = await UserService.get_user_dashboard(user_id)
    return dash.recent_sessions
```
**Problem:** Every call to `/api/v1/user/history` calls `get_user_dashboard()` which fetches ALL exam sessions AND practice sessions, does full JSON parsing, computes subject mastery, AI recommendations, etc. — just to return `recent_sessions`. This is extremely expensive and slow for users with many sessions.

**Solution:** Write a dedicated `get_user_history()` that queries only the two session tables and returns summaries — without computing mastery or recommendations.

---

#### BUG #4 — Exam Submit Allows Double Submission
**File:** `agent/Exam_Engine/simulation_service.py` → Lines 171–177
**Problem:** The code checks that the session exists, but NOT whether it's already `"submitted"`. A user can call `/submit` twice and it will re-grade and re-persist the report — potentially corrupting the score data if the second call has different answers.

**Solution:** Add check: `if row["status"] == "submitted": raise ValueError("Exam already submitted.")` before proceeding with grading.

---

#### BUG #5 — CORS Wildcard with Credentials (Security Misconfiguration)
**File:** `Route.py` → Lines 104–110
```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
```
**Problem:** Using `allow_origins=["*"]` together with `allow_credentials=True` is explicitly rejected by the CORS specification and browsers will block all credentialed requests (requests with cookies/auth headers). Additionally, even if it worked, it would allow any website to make authenticated API calls on behalf of users.

**Solution:** Change `allow_origins` to specific origins like `["http://localhost:8888", "http://localhost:3000", "https://yourdomain.com"]`.

---

#### BUG #6 — OTP Brute Force — No Rate Limiting or Attempt Limit
**File:** `agent/User_Engine/service.py` → `reset_password()` method
**Problem:** The password reset OTP is only 6 digits (1,000,000 combinations). There is NO limit on how many times someone can try `/api/v1/auth/reset-password`. An attacker can brute-force all 900,000 combinations (3-digit start at 100,000) in seconds since there is no rate limiter, no lockout, and no IP check.

**Solution:** 
- Add a `failed_attempts` column to `password_resets` table.
- Block after 5 wrong OTP attempts for an email.
- Add API rate limiting middleware (e.g. `slowapi`).

---

#### BUG #7 — `extract_user_id_from_request()` Returns `"guest_user"` as Silent Fallback
**File:** `Route.py` → Lines 453–461
```python
return fallback_user_id or "guest_user"
```
**Problem:** If no valid JWT is provided AND no `user_id` query param is given, the function silently returns `"guest_user"` as the user ID. This means any unauthenticated person can call `/api/v1/user/dashboard?user_id=user_abc123` or not provide any ID and get stats — instead of receiving a `401 Unauthorized`.

**Solution:** The Dashboard, History, and Profile APIs should enforce authentication — return `401` if no valid token is found, rather than silently continuing.

---

### 🟡 MEDIUM BUGS & LOGIC ISSUES

---

#### BUG #8 — Score Can Go Negative Without a Floor in Dashboard Total
**File:** `agent/User_Engine/service.py` → `total_score += sc`
**Problem:** The simulation submit correctly applies a floor of `max(0.0, ...)` on the net score before storage. But the dashboard sums raw `sc` values from `score_summary_json` which stores the pre-floored value. Minor inconsistency but can confuse users.

---

#### BUG #9 — Token Diagnostics Endpoint is Publicly Accessible
**File:** `Route.py` → Line 150
```python
@app.get("/api/v1/tokens/usage", ...)
async def get_token_diagnostics(...):
```
**Problem:** This endpoint returns all token usage (potentially expensive billing data). There is NO authentication check. Anyone can call it.

**Solution:** Add a simple admin API key check via request headers.

---

#### BUG #10 — `datetime.fromisoformat()` May Fail on Older Python Versions
**File:** `agent/Exam_Engine/simulation_service.py` → Line 198
```python
started_dt = datetime.fromisoformat(row["started_at"])
```
**Problem:** If `started_at` is stored with timezone offset (e.g. `2026-08-19T10:30:00+05:30`), this may fail on Python versions before 3.11 on some systems.

**Solution:** Use `dateutil.parser.parse()` or a consistent UTC-aware parser.

---

#### BUG #11 — Exam Submit Race Condition on Concurrent Requests
**File:** `agent/Exam_Engine/simulation_service.py` → Lines 189–195
**Problem:** The logic reads `answers_json` from DB, merges with `request.answers`, then grades. If `save-answer` and `submit` run concurrently, there's a race condition where the save may overwrite partial merged data.

**Solution:** Use a database-level transaction with exclusive lock for the submit operation.

---

## 🔐 PART 2: SECURITY SUMMARY

| Issue | Current State | Recommended Fix |
|:------|:-------------|:----------------|
| JWT Secret | Fallback hardcoded string | Force env variable, crash on default |
| Google OAuth | No signature verification | Use `google-auth` SDK |
| CORS | `allow_origins=["*"]` + credentials | Specific origin whitelist |
| Rate Limiting | None anywhere | Add `slowapi` or custom middleware |
| OTP Brute Force | No limit | Max 5 attempts, IP lockout |
| Token Usage API | No auth | Add admin key header check |
| Password Validation | No minimum strength check | Enforce min 8 chars, complexity |

---

## ⚡ PART 3: PERFORMANCE IMPROVEMENTS

| Issue | Impact | Fix |
|:------|:-------|:----|
| `get_user_history()` calls full dashboard | 3–5x slower | Separate dedicated DB query |
| No question caching | LLM called every exam start | Cache generated questions in `question_bank` table |
| Dashboard rebuilt every request | Wasted compute | Add 60-second in-memory LRU cache |
| No DB connection pool | Each request opens new connection | Use `aiosqlite` pool or async PostgreSQL |

---

## 🚀 PART 4: NEW FEATURES TO ADD

### 🧑‍🎓 Group 1 — Intelligent Learning Features

#### F1 — Smart Spaced Repetition Engine
**What it does:** Instead of random questions, track which questions the user got wrong and re-ask them after 1 day, 3 days, 7 days (like Anki flashcards). Scientifically proven to dramatically improve exam scores.
- Track `last_answered_at`, `next_review_at`, `repetition_count` per question per user.
- New table: `user_question_memory`
- Endpoint: `GET /api/v1/learn/due-cards?user_id=...`

#### F2 — AI-Powered Personalized Study Plan
**What it does:** After every 5 sessions, use Gemini to analyze the user's wrong answers and generate a personalized study plan with the top 3 weakest sub-topics and recommended question counts.
- Currently system only checks lowest accuracy subject — go deeper to sub-topics.
- Endpoint: `GET /api/v1/user/study-plan`

#### F3 — Adaptive Difficulty System
**What it does:** Start new users at "easy". Auto-promote to "medium" once they hit 70%+ accuracy, then "hard" at 80%+. Auto-downgrade if accuracy drops below 50%.
- Track `current_difficulty_level` in user profile.
- Pass it automatically to `PracticeStartRequest` when not manually specified.

---

### 🏆 Group 2 — Gamification & Engagement

#### F4 — Achievement Badges & Milestone System
**What it does:** Award visual badges for milestones:
- 🎯 "First Simulation" — Complete first exam
- 🔥 "Hot Streak 10" — 10 correct answers in a row
- ⭐ "Subject Master" — 80%+ accuracy in any subject  
- 📅 "7-Day Warrior" — Practice 7 days in a row
- Store in `user_badges` table. Show on profile and dashboard.

#### F5 — Daily Practice Goal Tracking
**What it does:** Users set a daily goal (e.g. "Do 20 questions per day"). System tracks completion and shows a progress ring. Sends reminder email at 8 PM if goal not met.
- Add `daily_goal_questions` to user profile.
- New table: `daily_activity(user_id, date, questions_done, goal_met)`

#### F6 — Practice Streak & Streak Protection
**What it does:** Show a daily login/practice streak (like Duolingo). If user has 5+ day streak, give a "Streak Freeze" they can use once a week to protect when they miss a day.
- Track `last_active_date` and `practice_streak_days` in users table.
- API: `GET /api/v1/user/streak`

---

### 📊 Group 3 — Analytics & Insights

#### F7 — Trend Charts & Time Series Analytics
**What it does:** Track accuracy per day/week so users can see if they're improving. Currently only total aggregates are available.
- New table: `daily_performance(user_id, date, subject, attempted, correct, score)`
- Endpoint: `GET /api/v1/user/performance-trend?days=30`
- Return data formatted for Chart.js line graphs in frontend.

#### F8 — Personalized Exam Readiness Score
**What it does:** Give users a single "Exam Readiness Score" (0–100) based on:
  - Subject mastery coverage
  - Average mock score vs. passing cutoff
  - Questions solved per week
  - Trend direction (improving or declining)
- Endpoint: `GET /api/v1/user/readiness-score?exam_id=gpsc_class1_2`
- Show on dashboard as a big gauge-style metric.

#### F9 — Anonymous Comparative Percentile Ranking
**What it does:** Show where a user ranks among ALL users who took the same exam — anonymously. *"You scored better than 73% of candidates who attempted GPSC Class 1-2."*
- Anonymized percentile from aggregate `exam_sessions` data.
- Endpoint: `GET /api/v1/exam/{exam_id}/percentile?score=45.5`

---

### 📝 Group 4 — Exam Content Features

#### F10 — Question Bookmarks (Save for Later)
**What it does:** Users can bookmark interesting or hard questions to revisit later.
- New table: `bookmarks(user_id, question_id, created_at)`
- Endpoints: `POST /api/v1/user/bookmarks`, `GET /api/v1/user/bookmarks`

#### F11 — Previous Year Questions (PYQ) Mode
**What it does:** Allow uploading real past exam papers and practicing them separately from AI-generated questions. Mark questions with `source: "PYQ_2024"` tag.
- Add `source` and `year` columns to `question_bank`.
- Endpoint: `POST /api/v1/admin/upload-pyq` (admin only)
- Candidate can select "PYQ Mode" in the exam builder.

#### F12 — Notes & Annotations on Review
**What it does:** During session review, users can add personal notes on any question (e.g. "Remember: Normal Saline = 0.9% NaCl"). Notes are saved and shown next time the topic appears.
- New table: `user_notes(user_id, question_id, note_text, created_at)`
- Endpoints: `POST /api/v1/user/notes`, `GET /api/v1/user/notes?question_id=...`

---

### 🔧 Group 5 — Admin & Operations

#### F13 — Admin Dashboard API
**What it does:** Admin-only APIs to monitor system health:
- Total registered users, active sessions today
- Most attempted exams, token cost per day
- Endpoint group: `/api/v1/admin/` (secured with admin API key)

#### F14 — Question Quality Feedback
**What it does:** Users can flag a question as "Wrong Answer" or "Poor Quality" during review. Admin reviews flagged questions.
- New table: `question_feedback(id, question_id, user_id, flag_type, comment, created_at)`
- Endpoint: `POST /api/v1/feedback/question`

#### F15 — Email Verification on Registration
**What it does:** Currently users register and are immediately active. Add email verification — send a verification link, don't allow login until verified.
- Add `is_email_verified` column to users table.
- Use existing SMTP email service to send verification link.
- Endpoint: `GET /api/v1/auth/verify-email?token=...`

---

## 📋 PART 5: IMPLEMENTATION PRIORITY ORDER

| Priority | Feature / Fix | Effort | Impact |
|:---------|:-------------|:-------|:-------|
| 🔴 P0 | Fix Google OAuth token verification | 1 day | Critical Security |
| 🔴 P0 | Fix JWT secret enforcement | 2 hours | Critical Security |
| 🔴 P0 | Fix double submit prevention | 2 hours | Data Integrity |
| 🔴 P0 | Fix CORS configuration | 1 hour | Security |
| 🟡 P1 | Add OTP rate limiting | 1 day | Security |
| 🟡 P1 | Fix history API performance (separate query) | 2 hours | Performance |
| 🟡 P1 | Add token usage auth check | 1 hour | Security |
| 🟡 P1 | Fix guest_user fallback — enforce 401 | 2 hours | Security |
| 🟢 P2 | F7 — Trend Charts API (daily performance table) | 2 days | Analytics |
| 🟢 P2 | F4 — Achievement Badges | 2 days | Engagement |
| 🟢 P2 | F5 — Daily Goal Tracking | 2 days | Engagement |
| 🟢 P2 | F1 — Spaced Repetition Engine | 3 days | Learning |
| 🟢 P3 | F8 — Exam Readiness Score | 2 days | Analytics |
| 🟢 P3 | F10 — Question Bookmarks | 1 day | UX |
| 🟢 P3 | F12 — Notes on Review | 2 days | UX |
| 🟢 P3 | F3 — Adaptive Difficulty | 2 days | Learning |
| 🔵 P4 | F9 — Percentile Ranking | 1 day | Social |
| 🔵 P4 | F11 — PYQ Mode | 3 days | Content |
| 🔵 P4 | F13 — Admin Dashboard | 3 days | Operations |
| 🔵 P4 | F14 — Question Feedback | 1 day | Quality |
| 🔵 P4 | F15 — Email Verification | 2 days | Auth |

---

> **Overall Assessment:** Your backend architecture is genuinely solid — good async patterns, proper LangGraph orchestration, PBKDF2 password hashing, and clean service-layer separation. The critical concerns are **Google OAuth bypass** (the most dangerous — fix immediately), **double-submit vulnerability**, **CORS misconfiguration**, and **OTP brute force**. Fixing all P0+P1 items takes roughly 3–4 days and brings this to true production-grade security. The features roadmap (especially Spaced Repetition, Readiness Score, and Trend Analytics) would make this a genuinely competitive exam prep platform in the Gujarat govt exam space.
