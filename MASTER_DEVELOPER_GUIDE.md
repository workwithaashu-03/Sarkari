# 📘 SarkariAI — Master Developer & Maintenance Guide

> **Author:** Aashu Baria  
> **Platform:** SarkariAI (Gujarat Government Competitive & Nursing Exam Practice Agent)  
> **Target Audience:** Future Developers & Maintainers  
> **Last Updated:** August 2026

---

## 📑 Table of Contents

1. [System Architecture (The 30,000-Foot View)](#1-system-architecture)
2. [Project Directory & File Structure](#2-project-directory--file-structure)
3. [Where All Data is Stored & Managed](#3-where-all-data-is-stored--managed)
4. [Step-by-Step: How to Add a New Exam](#4-step-by-step-how-to-add-a-new-exam)
5. [How the LangGraph AI Question Generator Works](#5-how-the-langgraph-ai-question-generator-works)
6. [Frontend Architecture & UI Maintenance](#6-frontend-architecture--ui-maintenance)
7. [Environment Variables Reference (.env)](#7-environment-variables-reference-env)
8. [Deployment & Ongoing Update Workflow](#8-deployment--ongoing-update-workflow)
9. [Troubleshooting & Maintenance Playbook](#9-troubleshooting--maintenance-playbook)

---

## 1. System Architecture

```
                                  ┌────────────────────────────────┐
                                  │      Candidate User Device     │
                                  │  (Mobile Browser / Desktop PC) │
                                  └───────────────┬────────────────┘
                                                  │ HTTP/HTTPS
                                                  ▼
┌───────────────────────────────────────────────────────────────────────────────────────────┐
│                               FASTAPI BACKEND (Route.py / index.py)                       │
│                                                                                           │
│  ┌───────────────────────┐   ┌───────────────────────────┐   ┌─────────────────────────┐  │
│  │   Static Frontend     │   │      Auth & Security      │   │    Admin & Telemetry    │  │
│  │  (Vanilla JS/CSS SPA) │   │ (JWT / Google OAuth / OTP)│   │ (Token Tracker / Feeds) │  │
│  └───────────────────────┘   └─────────────┬─────────────┘   └────────────┬────────────┘  │
│                                            │                              │               │
│  ┌─────────────────────────────────────────┼──────────────────────────────┴────────────┐  │
│  │                        EXAM ENGINE & ORCHESTRATION LAYER                            │  │
│  │                                                                                     │  │
│  │  ┌───────────────────┐    ┌─────────────────────┐    ┌───────────────────────────┐  │  │
│  │  │ Blueprint Manager │    │ Simulation Service  │    │ Practice Drill Service    │  │  │
│  │  │ (18+ JSON schemas)│    │ (Full Timed Mocks)  │    │ (Instant Topic Feedback)  │  │  │
│  │  └─────────┬─────────┘    └──────────┬──────────┘    └─────────────┬─────────────┘  │  │
│  │            │                         │                             │                │  │
│  │            ▼                         ▼                             ▼                │  │
│  │  ┌───────────────────────────────────────────────────────────────────────────────┐  │  │
│  │  │              LangGraph Multi-Agent Map-Reduce Question Generator              │  │  │
│  │  │        (Topic Planner -> Fan-Out Generator -> Evaluator / Deduplicator)       │  │  │
│  │  └───────────────────────────────────┬───────────────────────────────────────────┘  │  │
│  └──────────────────────────────────────┼──────────────────────────────────────────────┘  │
└─────────────────────────────────────────┼─────────────────────────────────────────────────┘
                                          │
                  ┌───────────────────────┴───────────────────────┐
                  ▼                                               ▼
     ┌────────────────────────┐                      ┌─────────────────────────┐
     │  SQLite Database (DB)  │                      │   Google Vertex AI /    │
     │    `exam_agent.db`     │                      │       Gemini API        │
     │ (Users, Tests, Scores) │                      │ (Gemini 2.5 Flash LLMs) │
     └────────────────────────┘                      └─────────────────────────┘
```

---

## 2. Project Directory & File Structure

Here is the exact map of every file and its responsibility:

```
Exam/
├── .env                              # Private environment variables (GCP, Gemini, SMTP, JWT)
├── .env.example                      # Public template of required environment variables
├── .gitignore                        # Git exclusion rules (prevents secret leaks)
├── Dockerfile                        # Production Docker container definition
├── docker-compose.yml                # 1-command container orchestration
├── Procfile                          # Cloud startup rule for Railway / Fly.io / Heroku
├── render.yaml                       # Cloud blueprint for Render.com 1-click deployment
├── requirements.txt                  # Python package dependencies
├── index.py                          # Application entrypoint (Uvicorn ASGI runner)
├── Route.py                          # Central FastAPI router & static SPA asset server
├── constants.py                      # Global constants, exam IDs, LLM models, and settings
├── exam_agent.db                     # SQLite production database
├── logo.svg                          # Official SarkariAI SVG logo (38x38 brand mark)
│
├── agent/                            # Core Intelligence & Business Logic Engines
│   ├── Blueprint_Manager/            # Exam Blueprints & Syllabus Store
│   │   ├── data/                     # 18+ Official Exam Blueprint JSON files
│   │   │   ├── gsssb_staff_nurse.json
│   │   │   ├── phc_staff_nurse_gujarat.json
│   │   │   ├── gmers_staff_nurse.json
│   │   │   ├── civil_hospital_staff_nurse_gujarat.json
│   │   │   ├── nuhm_urban_health_gujarat.json
│   │   │   ├── nhm_gujarat_cho.json
│   │   │   ├── amc_smc_staff_nurse.json
│   │   │   ├── gpssb_fhw_anm.json
│   │   │   ├── gpsc_nursing_tutor.json
│   │   │   ├── aiims_norcet.json
│   │   │   ├── gujarat_msc_nursing.json
│   │   │   ├── rrb_staff_nurse.json
│   │   │   ├── esic_nursing_officer.json
│   │   │   ├── gpsc_class_1_2.json
│   │   │   ├── gsssb_cce_group_ab.json
│   │   │   ├── gujarat_police_lrd.json
│   │   │   └── gpssb_talati.json
│   │   ├── __init__.py
│   │   └── service.py                # Blueprint retrieval & validation service
│   │
│   ├── Question_Generator_Agent/     # LangGraph AI Question Generation Engine
│   │   ├── agent.py                  # Map-Reduce graph builder (Fan-out generator)
│   │   ├── prompt.py                 # Structured prompts for Gujarati/English MCQs
│   │   ├── state.py                  # TypedDict graph state definitions
│   │   └── tools.py                  # Syllabus retrieval & formatting tools
│   │
│   ├── Exam_Engine/                  # Simulation & Practice Session Controllers
│   │   ├── simulation_service.py     # Full mock tests, timers, auto-grading, negative marking
│   │   └── practice_service.py       # Instant question-by-question topic drill feedback
│   │
│   ├── User_Engine/                  # Candidate Profile, Dashboard & History Analytics
│   │   └── service.py                # Session archives, accuracy stats, score calculations
│   │
│   ├── Rank_Climb_Engine/            # Gamified Sarkari Safar Progression Ladder
│   │   └── service.py                # XP awarding, rank tiers (Aspirant -> Officer), badges
│   │
│   └── Admin_Engine/                 # Telemetry, Token Cost & Candidate Management
│       └── service.py                # Live test feeds, API token analytics, popularity metrics
│
├── config/                           # Infrastructure, Database & Security
│   ├── auth_security.py              # Password hashing (bcrypt) & JWT token verification
│   ├── blueprint_store.py            # Pre-loads and caches JSON blueprints in memory
│   ├── database.py                   # Async SQLite database initialization & migrations
│   ├── email_service.py              # SMTP email delivery for candidate password reset OTPs
│   ├── logger.py                     # Structured color-coded logger for terminal & files
│   ├── memory.py                     # In-memory candidate session cache
│   └── token_tracker.py              # LLM token usage counter & dollar-cost estimation
│
├── model/                            # Pydantic Schemas & Data Contracts
│   ├── admin_schema.py               # Admin telemetry request/response models
│   ├── blueprint_schema.py           # Exam blueprint JSON validation schema
│   ├── question_schema.py            # Question, Option, and Session models
│   ├── rank_climb_schema.py          # XP and gamification schema
│   ├── schema.py                     # Base API response envelopes
│   └── user_schema.py                # User registration, login, and profile schemas
│
├── frontend/                         # Mobile-First Single Page Application (SPA)
│   ├── index.html                    # HTML5 shell with Google Fonts & metadata
│   ├── logo.svg                      # Static SVG logo
│   ├── css/                          # Modular Design System
│   │   ├── variables.css             # Colors, typography, spacing, bottom nav variables
│   │   ├── base.css                  # CSS reset, responsive typography, media queries
│   │   ├── components.css            # Buttons, Cards, Bottom Nav Bar, Modals, Badges
│   │   └── pages.css                 # Hero, History cards, Dashboard, Review layout
│   └── js/                           # Pure Vanilla JavaScript Modules
│       ├── config.js                 # Dynamic API URL auto-detection & app constants
│       ├── storage.js                # LocalStorage & SessionStorage wrapper (Auth/Theme)
│       ├── utils.js                  # HTML escaping, timers, toasts, breadcrumbs
│       ├── api.js                    # Fetch wrapper communicating with FastAPI backend
│       ├── router.js                 # Hash-based SPA router with protected routes
│       ├── app.js                    # Bootstrap, dynamic bottom nav, global theme toggle
│       └── pages/                    # 16 Individual Page Modules
│           ├── home.js               # Exam browser & category filter tabs
│           ├── exam-detail.js        # Syllabus overview & exam pattern viewer
│           ├── simulation-setup.js   # Timed mock test launcher
│           ├── simulation-exam.js    # Active test taking UI (timer, palette, auto-save)
│           ├── simulation-report.js  # Post-test scorecard & performance analytics
│           ├── practice-setup.js     # Instant topic drill configurator
│           ├── practice-exam.js      # Interactive drill test with live explanations
│           ├── practice-summary.js   # Practice session summary
│           ├── custom-exam-builder.js# 100% custom test creator (syllabus & timers)
│           ├── auth.js               # Sign In, Registration, Chrome Google login & OTP
│           ├── dashboard.js          # Candidate personal performance analytics
│           ├── profile.js            # Edit name, email, target exam, language preference
│           ├── history.js            # Responsive test archive (Cards on mobile, table on PC)
│           ├── session-review.js     # Question-by-question post-test review with solutions
│           ├── rank-climb.js         # Sarkari Safar gamification & milestone badges
│           └── admin-dashboard.js    # Live telemetry, token costs & candidate manager
│
└── tests/                            # Automated Pytest Suite
    ├── test_blueprints.py            # Validates all 18 JSON blueprints for schema compliance
    ├── test_exam_engine.py           # Verifies simulation, negative marking & practice logic
    └── test_routes.py                # API endpoint contract and integration tests
```

---

## 3. Where All Data is Stored & Managed

### A. Candidate & Test Database (`exam_agent.db`)
Stored locally in SQLite at `exam_agent.db` (created automatically on startup by [`config/database.py`](file:///c:/Users/aashu.baria/backup/Aashu_Baria/R&D/Exam/config/database.py)):

| Table Name | What it Stores |
|:---|:---|
| `users` | Candidate accounts: ID, Name, Email, Password Hash (bcrypt), Target Exam, Language, XP, Created Date. |
| `exam_sessions` | Test records: Session ID, User ID, Exam ID, Mode (`simulation`/`practice`), Score, Accuracy %, Time Spent, Total Marks, Status (`completed`/`in_progress`), Timestamp. |
| `session_questions` | All generated questions for a test session: Question Text, Options (A/B/C/D), Correct Answer, Selected Answer, Marks Awarded, Explanation, Subject. |
| `leaderboard_cache` | Cached rank climb candidate scores and milestones. |

### B. Exam Blueprints (In-Memory Cache)
- The raw source of truth for each exam is its JSON file inside `agent/Blueprint_Manager/data/`.
- On server boot, [`config/blueprint_store.py`](file:///c:/Users/aashu.baria/backup/Aashu_Baria/R&D/Exam/config/blueprint_store.py) parses and loads all JSON blueprints into memory so blueprint lookups take **< 1 millisecond**.

### C. Candidate Browser Storage (`LocalStorage`)
- `gepa_token`: Candidate JWT authentication token.
- `gepa_user`: Candidate profile object (Name, Email, Target Exam).
- `gepa_theme`: Theme state (`"light"` or `"dark"`).
- `gepa_chrome_google_account`: Saved Google account for 1-click Sign-In.

---

## 4. Step-by-Step: How to Add a New Exam

Adding a new exam takes **5 simple steps**:

### Step 1: Create the Blueprint JSON File
Create a new file in `agent/Blueprint_Manager/data/<new_exam_id>.json`:
```json
{
  "exam_id": "gpssb_mphw",
  "title": "GPSSB Multi Purpose Health Worker (MPHW Class-III)",
  "title_gujarati": "GPSSB મલ્ટી પર્પઝ હેલ્થ વર્કર (MPHW)",
  "conducting_body": "Gujarat Panchayat Service Selection Board (GPSSB)",
  "department": "nursing",
  "total_marks": 100,
  "total_questions": 100,
  "duration_minutes": 60,
  "negative_marking_per_wrong": 0.25,
  "default_language": "gu",
  "supported_languages": ["gu", "en"],
  "official_reference": "GPSSB MPHW Notification 2026",
  "syllabus_topics": [
    {
      "topic_id": "community_health",
      "name": "Community Health & Sanitation",
      "name_gujarati": "સમુદાય સ્વાસ્થ્ય અને સ્વચ્છતા",
      "weightage_percent": 50,
      "subtopics": ["Communicable Diseases", "National Health Programmes", "Vaccination Schedule"]
    },
    {
      "topic_id": "gujarati_lang",
      "name": "Gujarati Language & Grammar",
      "name_gujarati": "ગુજરાતી ભાષા અને વ્યાકરણ",
      "weightage_percent": 20,
      "subtopics": ["સમાસ", "સંધિ", "રૂઢિપ્રયોગો"]
    },
    {
      "topic_id": "general_knowledge",
      "name": "General Knowledge & Gujarat History",
      "name_gujarati": "સામાન્ય જ્ઞાન અને ગુજરાતનો ઇતિહાસ",
      "weightage_percent": 30,
      "subtopics": ["Current Affairs", "Gujarat Geography", "Panchayati Raj"]
    }
  ]
}
```

### Step 2: Register the Exam ID in `constants.py`
Open [`constants.py`](file:///c:/Users/aashu.baria/backup/Aashu_Baria/R&D/Exam/constants.py) and add the new ID:
```python
SUPPORTED_EXAMS: List[str] = [
    # ... existing exams ...
    "gpssb_mphw",  # Add your new exam ID here
]
```

### Step 3: Add Category in Frontend Home Page
Open [`frontend/js/pages/home.js`](file:///c:/Users/aashu.baria/backup/Aashu_Baria/R&D/Exam/frontend/js/pages/home.js) and add it to `getExamCategory(examId)`:
```javascript
getExamCategory(examId) {
  const gujaratNursing = [
    'gsssb_staff_nurse',
    'phc_staff_nurse_gujarat',
    'gpssb_mphw', // Add here
    // ...
  ];
  if (gujaratNursing.includes(examId)) return 'nursing_gujarat';
  // ...
}
```

### Step 4: Add Option to Registration & Profile Dropdowns
Add `<option value="gpssb_mphw">🩺 GPSSB MPHW</option>` to:
- [`frontend/js/pages/auth.js`](file:///c:/Users/aashu.baria/backup/Aashu_Baria/R&D/Exam/frontend/js/pages/auth.js)
- [`frontend/js/pages/profile.js`](file:///c:/Users/aashu.baria/backup/Aashu_Baria/R&D/Exam/frontend/js/pages/profile.js)

### Step 5: Verify
Run the automated blueprint test:
```bash
pytest tests/test_blueprints.py
```
Your new exam is immediately live across the entire system!

---

## 5. How the LangGraph AI Question Generator Works

The Question Generator uses **LangGraph's dynamic Map-Reduce pattern** located in [`agent/Question_Generator_Agent/agent.py`](file:///c:/Users/aashu.baria/backup/Aashu_Baria/R&D/Exam/agent/Question_Generator_Agent/agent.py):

1. **`route_and_plan` node:** Reads the requested blueprint, calculates question distribution across topics using percentage weights, and splits the request into sub-tasks.
2. **`generate_topic_batch` node (Dynamic Fan-Out):** Dispatches parallel LLM calls for each syllabus topic using LangGraph's `Send()` API. Each prompt requests authentic Gujarati/English MCQs matching official exam patterns.
3. **`evaluate_and_deduplicate` node (Reduce):** Collects all generated questions, validates JSON format (4 options, 1 correct key), removes duplicates, balances difficulty, and attaches detailed solutions.

---

## 6. Frontend Architecture & UI Maintenance

The frontend is a **pure Vanilla JS Single Page Application (SPA)** with zero build tools (no Webpack, Vite, or npm install required).

### Key Rules for Frontend Edits:
- **Router (`frontend/js/router.js`):** Routes are hash-based (e.g. `#/`, `#/dashboard`, `#/history`).
- **Dynamic API Auto-Detection (`frontend/js/config.js`):** In development (port 3000), connects to `localhost:8888`. In production, connects automatically to `window.location.origin`.
- **Design Tokens (`frontend/css/variables.css`):** All colors, margins, fonts, and z-indices are centrally defined CSS custom properties.
- **Mobile-First Bottom Nav (`frontend/js/app.js`):** The persistent bottom navigation bar automatically updates active states and auto-hides during active tests.

---

## 7. Environment Variables Reference (.env)

| Variable | Type | Example | Purpose |
|:---|:---|:---|:---|
| `HOST` | String | `0.0.0.0` | Bind host IP address |
| `PORT` | Integer | `8888` | Port to listen on (auto-bound in cloud) |
| `DEBUG_MODE` | Boolean | `false` | Disable debug logs in production |
| `LLM_PROVIDER` | String | `vertexai` / `gemini` | Choose between GCP Vertex AI or Google Gemini API |
| `GEMINI_API_KEY` | String | `AIzaSy...` | Gemini API key (if `LLM_PROVIDER=gemini`) |
| `GOOGLE_CLOUD_PROJECT` | String | `aiml-ugc` | GCP Project ID (if `LLM_PROVIDER=vertexai`) |
| `GCP_SA_PRIVATE_KEY` | String | `"-----BEGIN..."` | GCP Service Account private key |
| `SMTP_HOST` | String | `smtp.gmail.com` | SMTP host for candidate OTP reset emails |
| `SMTP_PORT` | Integer | `587` | SMTP port (TLS) |
| `SMTP_USER` | String | `you@gmail.com` | Email address sending OTPs |
| `SMTP_PASS` | String | `"app password"` | Gmail App Password (16 characters) |
| `JWT_SECRET_KEY` | String | `random_32_chars` | Secret key signing candidate JWT auth tokens |
| `ADMIN_API_KEY` | String | `admin_secret` | Secret key for `/api/admin/...` endpoints |
| `ALLOWED_ORIGINS` | String | `*` | CORS allowed origins |

---

## 8. Deployment & Ongoing Update Workflow

### To Make Changes and Update Production:
1. Make your code changes in your local IDE.
2. Test locally:
   ```bash
   python index.py
   ```
3. Commit and push to GitHub:
   ```powershell
   git add .
   git commit -m "Description of changes made"
   git push
   ```
4. Render / Cloud hosting will automatically detect the push and redeploy your live site in ~45 seconds!

---

## 9. Troubleshooting & Maintenance Playbook

### Q1: "Candidates report they didn't receive the OTP email."
- Check if `SMTP_USER` and `SMTP_PASS` in your Render Environment Variables are set correctly.
- Gmail requires an **App Password** (not your regular Gmail login password). Generate one at [Google App Passwords](https://myaccount.google.com/apppasswords).

### Q2: "How do I backup candidate test data?"
- The database is a single file: `exam_agent.db`.
- To back it up, simply copy `exam_agent.db` to a secure backup folder.

### Q3: "How do I inspect the SQLite database directly?"
- Run in terminal:
  ```bash
  sqlite3 exam_agent.db
  .tables
  SELECT email, name, target_exam FROM users;
  SELECT session_id, user_id, exam_id, score, accuracy_percentage FROM exam_sessions ORDER BY timestamp DESC LIMIT 10;
  .quit
  ```

### Q4: "I updated a blueprint JSON, but questions still use old topics."
- Restart the backend so `config/blueprint_store.py` re-reads the JSON files into memory:
  - Locally: Press `Ctrl + C` and rerun `python index.py`.
  - On Render: Click **Manual Deploy** → **Deploy latest commit**.
