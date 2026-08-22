# 📚 Gujarat State Government & Nursing Exam Practice Agent — Comprehensive Project Overview

> **Target Audience:** AI Agents, Senior Full-Stack / AIML Engineers, System Architects.  
> **Purpose:** This document provides the complete end-to-end architecture, codebase map, AI orchestration workflows, database schemas, API specifications, and operational guides for the Gujarat State Exam Practice Agent platform. Any AI agent reading this single file will have 100% complete understanding of the entire system without needing external context.

---

## 📑 Table of Contents
1. [Executive Summary & System Purpose](#1-executive-summary--system-purpose)
2. [Technology Stack Matrix](#2-technology-stack-matrix)
3. [Project Directory & File Structure](#3-project-directory--file-structure)
4. [Multi-Agent AI Architecture (LangGraph)](#4-multi-agent-ai-architecture-langgraph)
5. [Exam Blueprints & Domain Taxonomy Catalog](#5-exam-blueprints--domain-taxonomy-catalog)
6. [Dual Engine Execution Workflows](#6-dual-engine-execution-workflows)
7. [Database Architecture & SQLite Schema](#7-database-architecture--sqlite-schema)
8. [Candidate Authentication & Security Subsystem](#8-candidate-authentication--security-subsystem)
9. [Complete REST API & SSE Streaming Reference](#9-complete-rest-api--sse-streaming-reference)
10. [Frontend Architecture & Responsive Design System](#10-frontend-architecture--responsive-design-system)
11. [Configuration & Environment Variables Reference](#11-configuration--environment-variables-reference)
12. [System Diagnostics, Token Tracking & Logging](#12-system-diagnostics-token-tracking--logging)
13. [Quickstart & Execution Guide](#13-quickstart--execution-guide)

---

## 1. Executive Summary & System Purpose

The **Gujarat State Government & Nursing Exam Practice Agent** is an enterprise-grade, AI-orchestrated testing and preparation platform tailored specifically for Gujarat State competitive exams and major healthcare/nursing recruitment examinations in India.

### Core Capabilities:
- **Intelligent Syllabus Alignment:** Pre-configured with official syllabi, subject weightages, marking schemes (including official negative marking rates like `-0.25`, `-0.33`), and multi-language support (Gujarati & English).
- **LangGraph Multi-Agent Fan-Out:** Uses a Map-Reduce agentic workflow with parallel topic workers to generate psychometrically balanced, Bloom's Taxonomy-verified Multiple Choice Questions (MCQs) in real time or streamed via Server-Sent Events (SSE).
- **Dual Execution Engine:**
  - **Timed Exam Simulation Mode (Batch Mode):** Replicates the actual exam hall experience with countdown timers, public question scrubbing (answers/explanations safely withheld until submission), auto-saving answers buffer, and detailed diagnostic report cards.
  - **Instant Practice Drill Mode (Immediate Mode):** Sub-10ms evaluation per question with streak tracking, instant right/wrong feedback, and pre-generated clinical/conceptual explanations without recurring LLM latency.
- **100% Dynamic Custom Exam Builder:** Allows candidates to specify any custom exam title, subject, custom topic list, custom syllabus notes, question count, marking rules, and launch either mode on-the-fly.
- **Candidate Analytics & Review:** Aggregates overall accuracy, streaks, subject mastery breakdown, AI-generated performance diagnostics, and question-by-question historical reviews.
- **Modern Responsive Frontend:** Vanilla JS Single Page Application (SPA) with zero build tools required, supporting mobile phones (with slide-out drawer and bottom-sheet question palette), tablets, laptops, and dark/light themes.

---

## 2. Technology Stack Matrix

| Layer | Technologies Used | Key Libraries & Frameworks |
| :--- | :--- | :--- |
| **Backend Framework** | Python 3.10+, FastAPI, Uvicorn, ASGI | `fastapi`, `uvicorn`, `pydantic`, `starlette` |
| **Agentic AI & Orchestration** | LangGraph, LangChain, Google GenAI SDK | `langgraph`, `langchain-google-genai`, `google-genai` |
| **LLM Providers** | Google Gemini API & GCP Vertex AI | `gemini-2.5-flash` (Generator), `gemini-2.5-flash-lite` (Router), `text-embedding-004` |
| **Database & Persistence** | Async SQLite in Write-Ahead-Logging (WAL) Mode | `aiosqlite`, SQLite 3 |
| **Vector Search / RAG** | Ingestion & Qdrant Vector Client | `qdrant-client`, fastembed |
| **Security & Auth** | Cryptographic Salted Hashing & JWT | PBKDF2-HMAC-SHA256, HMAC-SHA256 JWT, Python `secrets` |
| **Email Subsystem** | Async SMTP Email Client | `aiosmtplib`, `email.mime` |
| **Frontend Core** | HTML5, Vanilla JavaScript (ES6+), CSS3 Variables | Single Page Application (SPA) Hash Router, FontAwesome Icons |
| **Design System** | Custom CSS3 Design System with Glassmorphism | CSS Grid, Flexbox, Mobile Drawer, Bottom-Sheet Modals |

---

## 3. Project Directory & File Structure

```
c:/Users/aashu.baria/backup/Aashu_Baria/R&D/Exam/
├── .env                              # Environment configuration (LLM keys, DB, SMTP, JWT)
├── .env.example                      # Template environment file
├── index.py                          # Application entry point (runs Uvicorn on PORT 8888)
├── Route.py                          # Central FastAPI router (all API endpoints & static mount)
├── constants.py                      # Global configuration, LLM parameters, region pools
├── requirements.txt                  # Python dependencies
├── exam_agent.db                     # SQLite database file (WAL mode)
│
├── agent/                            # Core Agentic & Business Logic Subsystems
│   ├── Blueprint_Manager/            # Exam Syllabus & Rules Manager
│   │   ├── data/                     # 18+ Official JSON Blueprint files
│   │   │   ├── gsssb_staff_nurse.json
│   │   │   ├── phc_staff_nurse_gujarat.json
│   │   │   ├── gmers_staff_nurse.json
│   │   │   ├── civil_hospital_staff_nurse_gujarat.json
│   │   │   ├── nuhm_urban_health_gujarat.json
│   │   │   ├── amc_smc_staff_nurse.json
│   │   │   ├── nhm_gujarat_cho.json
│   │   │   ├── gpssb_fhw_anm.json
│   │   │   ├── gpsc_nursing_tutor.json
│   │   │   ├── aiims_norcet.json
│   │   │   ├── esic_nursing_officer.json
│   │   │   ├── rrb_staff_nurse.json
│   │   │   ├── gujarat_msc_nursing.json
│   │   │   ├── gpsc_class_1_2.json
│   │   │   ├── gsssb_cce_group_ab.json
│   │   │   ├── gpssb_talati.json
│   │   │   ├── gujarat_police_lrd.json
│   │   │   └── tat_tet.json
│   │   └── service.py                # Blueprint loading, syllabus validation & allocation planning
│   │
│   ├── Question_Generator_Agent/     # LangGraph Question Generation Agent
│   │   ├── agent.py                  # LangGraph Map-Reduce StateGraph definition & nodes
│   │   ├── prompt.py                 # System prompts for Router, Topic Worker & Verifier
│   │   ├── state.py                  # TypedDict AgentState definitions
│   │   └── tools.py                  # Helper utilities for validation & LLM calls
│   │
│   ├── Exam_Engine/                  # Test Delivery & Evaluation Engines
│   │   ├── simulation_service.py     # Timed Exam Simulation: start, auto-save, grade, report
│   │   └── practice_service.py       # Instant Drill Mode: step-by-step evaluation, streak tracking
│   │
│   ├── User_Engine/                  # Candidate Accounts & Analytics Service
│   │   └── service.py                # Auth, Google login, OTP reset, Dashboard metrics, Review
│   │
│   └── Knowledge_RAG/                # RAG & Knowledge Ingestion Subsystem
│       ├── ingestion.py              # Syllabus document chunking & embedding pipeline
│       └── qdrant_client.py          # Vector database connector for Qdrant
│
├── config/                           # System Configuration & Service Clients
│   ├── database.py                   # Async SQLite connection manager & table init
│   ├── auth_security.py              # PBKDF2 hashing, salt generation, JWT sign/verify
│   ├── blueprint_store.py            # In-memory blueprint caching and lookup
│   ├── email_service.py              # Async SMTP client for password reset OTP delivery
│   ├── logger.py                     # Structured console & file logging utilities
│   ├── memory.py                     # Short-term thread memory wrappers
│   └── token_tracker.py              # Granular prompt/completion token usage tracking
│
├── model/                            # Pydantic Schemas & Data Transfer Objects
│   ├── schema.py                     # Standard API response wrappers & health schema
│   ├── blueprint_schema.py           # ExamBlueprint, Subject, Topic, Rules schema
│   ├── question_schema.py            # MCQQuestion, PublicQuestion, ExamStart/Submit, Practice schemas
│   └── user_schema.py                # Auth, Profile, Dashboard, SubjectMastery, Review schemas
│
├── frontend/                         # Pure Vanilla JavaScript & CSS SPA Frontend
│   ├── index.html                    # Single HTML entry point with layout outlet
│   ├── README.md                     # Frontend documentation & design guide
│   ├── css/                          # Modern Design System Stylesheets
│   │   ├── variables.css             # Color palette, spacing, typography, z-index tokens
│   │   ├── base.css                  # CSS Reset, typography, responsive grids (.grid-4, .grid-2)
│   │   ├── components.css            # Navbar, buttons, cards, mobile drawer, bottom sheet
│   │   └── pages.css                 # Hero, filter chips, dashboard grid, review badges
│   └── js/                           # Frontend Logic & Dynamic Route Controllers
│       ├── app.js                    # Core App initializer, Header renderer, drawer logic
│       ├── router.js                 # Hash-based Single Page Router (`#/`, `#/dashboard`, etc.)
│       ├── api.js                    # Fetch wrapper with Bearer token injection
│       ├── storage.js                # LocalStorage & SessionStorage state management
│       ├── utils.js                  # Formatting, toast notifications, breadcrumbs, modals
│       └── pages/                    # Page View Components
│           ├── home.js               # Exam catalog with category tabs & custom test CTA
│           ├── custom-exam-builder.js# 100% custom paper builder (delivery mode, topics, rules)
│           ├── simulation-exam.js    # Exam simulation with countdown, palette & bottom sheet
│           ├── practice-exam.js      # Single-question drill with instant feedback & streaks
│           ├── exam-summary.js       # Submission report card with subject breakdown
│           ├── dashboard.js          # Candidate dashboard (4 KPIs, mastery radar, recs)
│           ├── session-review.js     # Question-by-question comparative review & explanations
│           ├── history.js            # Past test archive table with filters
│           ├── profile.js            # Candidate profile & target exam management
│           └── auth.js               # Login, Register, Google Sign-in, OTP Password Reset
│
└── Docs/                             # Architectural Documentation & Roadmaps
    ├── First_Plan.md                 # Original system blueprint & design specification
    ├── Issues.md                     # Backend security & logic audit report
    ├── examsss.txt                   # Reference syllabus data
    └── plan.txt                      # Project milestone notes
```

---

## 4. Multi-Agent AI Architecture (LangGraph)

The question generation process is governed by a **Map-Reduce StateGraph** built using LangGraph. This architecture ensures high-throughput question generation while maintaining strict compliance with official syllabi and Bloom's Taxonomy.

### LangGraph Workflow Diagram

```
                           ┌───────────────────────────┐
                           │    Client Request / API   │
                           └─────────────┬─────────────┘
                                         │
                                         ▼
                           ┌───────────────────────────┐
                           │    topic_router_node      │
                           │  (gemini-2.5-flash-lite)  │
                           │  Allocates Chunks & Topics│
                           └─────────────┬─────────────┘
                                         │
                 ┌───────────────────────┼───────────────────────┐
                 │ (Parallel Map Fan-Out)│ (Parallel Map Fan-Out)│
                 ▼                       ▼                       ▼
      ┌─────────────────────┐ ┌─────────────────────┐ ┌─────────────────────┐
      │ topic_worker_node 1 │ │ topic_worker_node 2 │ │ topic_worker_node N │
      │ (gemini-2.5-flash)  │ │ (gemini-2.5-flash)  │ │ (gemini-2.5-flash)  │
      │ Chunk 1 (1-5 Qs)    │ │ Chunk 2 (1-5 Qs)    │ │ Chunk N (1-5 Qs)    │
      └──────────┬──────────┘ └──────────┬──────────┘ └──────────┬──────────┘
                 │                       │                       │
                 └───────────────────────┼───────────────────────┘
                                         │
                                         ▼
                           ┌───────────────────────────┐
                           │   quality_verifier_node   │
                           │   Validates format, opts, │
                           │   correctness & Bloom's   │
                           └─────────────┬─────────────┘
                                         │
                                         ▼
                           ┌───────────────────────────┐
                           │       reducer_node        │
                           │  Deduplicates, re-indexes │
                           │  and formats final paper  │
                           └─────────────┬─────────────┘
                                         │
                                         ▼
                           ┌───────────────────────────┐
                           │   SQLite / Client Stream  │
                           └───────────────────────────┘
```

### Node Responsibilities:
1. **`topic_router_node`**:
   - Analyzes target exam blueprint or custom topic constraints.
   - Calculates proportional question distributions across subjects.
   - Splits total target into bite-sized chunk tasks (default chunk size: 5 questions) for parallel worker execution.
2. **`topic_worker_node` (Parallel Fan-Out)**:
   - Receives chunk specifications (subject, topic, target difficulty, language, grounding notes).
   - Generates structured MCQs with:
     - Clear clinical/practical/conceptual question stems.
     - 4 plausible, mutually exclusive options (labeled `A`, `B`, `C`, `D`).
     - Exactly one unambiguous correct option.
     - In-depth rationale explaining why the correct option is right and why distractors are wrong.
3. **`quality_verifier_node`**:
   - Inspects generated questions for syntax errors, option duplication, or factual mismatches.
   - Auto-corrects minor formatting issues.
4. **`reducer_node`**:
   - Collects all worker chunk outputs.
   - Deduplicates identical question stems.
   - Assigns sequential 1-based indices and builds the final consolidated question paper.
   - Records total token usage in `token_logs`.

---

## 5. Exam Blueprints & Domain Taxonomy Catalog

The platform includes 18+ built-in official exam blueprints in `agent/Blueprint_Manager/data/`. Each blueprint JSON defines:
- **Conducting Body & Version:** Official recruitment board (GSSSB, GPSC, GPSSB, AIIMS, ESIC, AMC, COH, NHM, GMERS, etc.).
- **Scoring Rules:** Total questions, total marks, marks per correct answer, negative marking penalty (e.g. `0.25` for 1/4th deduction, `0.33` for 1/3rd deduction), and standard time limit in minutes.
- **Language Support:** Gujarati (`gu`), English (`en`), or Bilingual.
- **Subject & Topic Hierarchy:** Weighted distribution across domains.

### Summary Catalog of Pre-Loaded Blueprints:

| Blueprint ID | Exam Title | Conducting Body | Total Qs | Marks | Negative Mark | Duration |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `gsssb_staff_nurse` | GSSSB / CHC Staff Nurse Class-3 | GSSSB & Health Dept | 200 | 200.0 | `-0.25` | 180 min |
| `phc_staff_nurse_gujarat` | Gujarat PHC Staff Nurse (Arogya Sathi) | Health & Family Welfare Dept | 150 | 150.0 | `0.00` | 90 min |
| `gmers_staff_nurse` | GMERS Medical College Staff Nurse | GMERS Society Hospitals | 150 | 150.0 | `-0.25` | 120 min |
| `civil_hospital_staff_nurse_gujarat` | Gujarat Civil Hospital Staff Nurse (COH Pattern) | Commissionerate of Health | 210 | 210.0 | `-0.25` | 240 min |
| `nuhm_urban_health_gujarat` | NUHM Urban Health Society Staff Nurse | NUHM & Urban Health Societies | 100 | 100.0 | `0.00` | 90 min |
| `amc_smc_staff_nurse` | AMC & SMC Municipal Corporation Staff Nurse | Municipal Corporations | 200 | 200.0 | `-0.25` | 180 min |
| `nhm_gujarat_cho` | NHM Gujarat Community Health Officer (CHO) | NHM Gujarat | 100 | 100.0 | `-0.25` | 120 min |
| `gpssb_fhw_anm` | GPSSB Female Health Worker (FHW / ANM) | GPSSB Gujarat | 100 | 100.0 | `-0.25` | 60 min |
| `gpsc_nursing_tutor` | GPSC Nursing Tutor & Principal Class-2 | GPSC | 150 | 150.0 | `-0.25` | 120 min |
| `aiims_norcet` | AIIMS NORCET Nursing Officer Recruitment | AIIMS New Delhi | 100 | 100.0 | `-0.33` | 90 min |
| `esic_nursing_officer` | ESIC Nursing Officer All-India Exam | ESIC / UPSC | 100 | 100.0 | `-0.25` | 120 min |
| `rrb_staff_nurse` | RRB Staff Nurse (Indian Railways) | Railway Recruitment Board | 100 | 100.0 | `-0.33` | 90 min |
| `gujarat_msc_nursing` | Gujarat University Post-Basic & MSc Nursing Entrance | Gujarat University | 100 | 100.0 | `0.00` | 90 min |
| `gpsc_class_1_2` | GPSC Gujarat Administrative Service Class 1 & 2 | GPSC | 200 | 200.0 | `-0.30` | 180 min |
| `gsssb_cce_group_ab` | GSSSB CCE Combined Competitive Exam (Group A & B) | GSSSB | 100 | 100.0 | `-0.25` | 60 min |
| `gpssb_talati` | GPSSB Talati cum Mantri / Junior Clerk | GPSSB | 100 | 100.0 | `-0.33` | 60 min |
| `gujarat_police_lrd` | Gujarat Police Constable / Lokrakshak (LRD) | Police Board | 100 | 100.0 | `-0.25` | 120 min |
| `tat_tet` | Gujarat TET-I / TET-II / TAT Teachers Aptitude Test | SEB Gujarat | 150 | 150.0 | `0.00` | 90 min |

### Dynamic Custom Blueprints:
When a user launches a test from the **Custom Exam Builder**, `blueprint_service.create_dynamic_custom_blueprint()` dynamically constructs an in-memory `ExamBlueprint` with custom subjects, custom topics, user-defined duration, and custom negative marking.

---

## 6. Dual Engine Execution Workflows

### Engine 1: Timed Exam Simulation Mode (`simulation_service.py`)
Replicates the actual state exam hall experience:
1. **Start Session (`/api/v1/exam/simulation/start`):**
   - Generates the full question paper via LangGraph.
   - Stores full questions (including correct answers and explanations) securely in `exam_sessions.questions_json`.
   - **Data Scrubbing:** Returns `PublicQuestion` objects to the client — stripping out `correct_option_id` and `explanation` so answer keys cannot be inspected via browser DevTools.
   - Initializes countdown timer based on `time_limit_seconds`.
2. **Auto-Save Answer (`/api/v1/exam/simulation/save-answer`):**
   - As the candidate selects answers or flags questions for review, the frontend asynchronously saves each answer.
   - Tracks `selected_option`, `time_spent_seconds`, and `is_marked_for_review`.
3. **Submit & Grade (`/api/v1/exam/simulation/submit`):**
   - Validates all responses against stored answer keys with zero additional LLM latency.
   - Applies exam-accurate negative marking:
     $$\text{Net Score} = (\text{Correct} \times \text{Marks}) - (\text{Wrong} \times \text{Negative Mark Rate})$$
   - Computes subject-wise score breakdown, percentage, and accuracy.
   - Returns the complete `ExamReportCard` and marks session as `submitted`.

### Engine 2: Instant Practice Drill Mode (`practice_service.py`)
Designed for rapid learning and concept retention:
1. **Start Drill (`/api/v1/exam/practice/start`):**
   - Pre-generates the question set for the selected topic.
   - Returns the first question to the candidate.
2. **Submit Single Answer (`/api/v1/exam/practice/submit-answer`):**
   - Instantly evaluates candidate's selected option in `< 10ms`.
   - Returns `is_correct`, `correct_option_id`, running score, updated streak counter, and the full clinical/conceptual explanation.
3. **Session Progression & Conclusion (`/api/v1/exam/practice/end`):**
   - Increments question counter. When the last question is answered, finalizes score and updates candidate mastery records.

---

## 7. Database Architecture & SQLite Schema

Database file: `exam_agent.db`  
Configured with **Write-Ahead-Logging (WAL Mode)** and `PRAGMA synchronous = NORMAL` for high concurrency.

```sql
-- 1. Blueprints Table
CREATE TABLE IF NOT EXISTS exam_blueprints (
    exam_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    conducting_body TEXT NOT NULL,
    version TEXT NOT NULL,
    total_questions INTEGER NOT NULL,
    total_marks REAL NOT NULL,
    duration_minutes INTEGER NOT NULL,
    negative_marking REAL NOT NULL,
    supported_languages TEXT NOT NULL,
    blueprint_json TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- 2. Question Bank Table (Persisted MCQs)
CREATE TABLE IF NOT EXISTS question_bank (
    id TEXT PRIMARY KEY,
    exam_id TEXT NOT NULL,
    subject TEXT NOT NULL,
    topic TEXT NOT NULL,
    difficulty TEXT NOT NULL,
    language TEXT NOT NULL,
    marks REAL NOT NULL,
    negative_marks REAL NOT NULL,
    question_text TEXT NOT NULL,
    options_json TEXT NOT NULL,
    correct_option_id TEXT NOT NULL,
    explanation TEXT NOT NULL,
    bloom_taxonomy_level TEXT,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_qb_exam ON question_bank(exam_id, subject, topic);

-- 3. Exam Simulation Sessions Table (Batch Mode)
CREATE TABLE IF NOT EXISTS exam_sessions (
    session_id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    exam_id TEXT NOT NULL,
    mode TEXT NOT NULL,
    language TEXT NOT NULL,
    status TEXT NOT NULL,                  -- 'in_progress', 'submitted', 'abandoned'
    total_questions INTEGER NOT NULL,
    total_marks REAL NOT NULL,
    time_limit_seconds INTEGER NOT NULL,
    started_at TEXT NOT NULL,
    submitted_at TEXT,
    duration_seconds INTEGER,
    questions_json TEXT NOT NULL,
    answers_json TEXT NOT NULL,
    score_summary_json TEXT
);
CREATE INDEX IF NOT EXISTS idx_exam_user ON exam_sessions(user_id, status);

-- 4. Practice Drill Sessions Table (Immediate Mode)
CREATE TABLE IF NOT EXISTS practice_sessions (
    session_id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    exam_id TEXT NOT NULL,
    subject TEXT NOT NULL,
    topic TEXT,
    difficulty TEXT NOT NULL,
    language TEXT NOT NULL,
    status TEXT NOT NULL,                  -- 'in_progress', 'completed'
    current_index INTEGER NOT NULL DEFAULT 0,
    total_questions INTEGER NOT NULL,
    correct_count INTEGER NOT NULL DEFAULT 0,
    wrong_count INTEGER NOT NULL DEFAULT 0,
    unattempted_count INTEGER NOT NULL DEFAULT 0,
    current_score REAL NOT NULL DEFAULT 0.0,
    streak INTEGER NOT NULL DEFAULT 0,
    max_streak INTEGER NOT NULL DEFAULT 0,
    questions_json TEXT NOT NULL,
    answers_history_json TEXT NOT NULL,
    started_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_practice_user ON practice_sessions(user_id, status);

-- 5. Candidate Accounts Table
CREATE TABLE IF NOT EXISTS users (
    user_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    salt TEXT NOT NULL,
    target_exam TEXT,
    preferred_language TEXT DEFAULT 'gu',
    auth_provider TEXT DEFAULT 'local',    -- 'local' or 'google'
    google_id TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);

-- 6. Password Reset OTP Table
CREATE TABLE IF NOT EXISTS password_resets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL,
    otp_code TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    used INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_pwd_resets ON password_resets(email, otp_code);

-- 7. Token Consumption Logs
CREATE TABLE IF NOT EXISTS token_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT,
    request_id TEXT,
    node_name TEXT NOT NULL,
    model_name TEXT NOT NULL,
    prompt_tokens INTEGER NOT NULL,
    completion_tokens INTEGER NOT NULL,
    total_tokens INTEGER NOT NULL,
    created_at TEXT NOT NULL
);
```

---

## 8. Candidate Authentication & Security Subsystem

Implemented in `config/auth_security.py` and `agent/User_Engine/service.py`:

1. **Password Hashing:**
   - **Algorithm:** PBKDF2-HMAC-SHA256 with 100,000 iterations.
   - **Salt:** 16-byte cryptographically secure random salt generated via `secrets.token_hex(16)`.
   - **Comparison:** Constant-time hash verification via `hmac.compare_digest()`.
2. **JWT Session Tokens:**
   - URL-safe Base64 HMAC-SHA256 tokens.
   - Embeds `user_id`, `email`, `name`, issued-at (`iat`), and expiration (`exp`, default 30 days).
   - Injected in HTTP requests via `Authorization: Bearer <TOKEN>` header.
3. **Password Reset Flow (OTP via Email):**
   - Generates 6-digit cryptographic OTP (`secrets.randbelow(900000) + 100000`).
   - Valid for 15 minutes.
   - Dispatches HTML-formatted email to candidate via asynchronous SMTP (`config/email_service.py`).
4. **Google Identity / OAuth Integration:**
   - Supports Google Sign-In with automatic candidate account provisioning.

---

## 9. Complete REST API & SSE Streaming Reference

Base URL: `http://localhost:8888`

### A. System & Diagnostics
- `GET /health` — Health check verifying SQLite WAL status, Gemini config, and loaded blueprints.
- `GET /api/v1/tokens/usage?session_id={id}` — Token diagnostics and cost tracking breakdown.

### B. Exam Blueprints & Syllabi
- `GET /api/v1/blueprints` — List all 14+ available exam blueprints and summary metrics.
- `GET /api/v1/blueprints/{exam_id}` — Get full syllabus, subject weights, duration, and marking rules.
- `GET /api/v1/blueprints/{exam_id}/topics` — Get hierarchical subject/topic taxonomy.

### C. Question Generation Engine
- `POST /api/v1/questions/generate` — Non-streaming batch question generation.
- `POST /api/v1/questions/generate/stream` — **SSE Streaming Endpoint**. Emits live events:
  - `type: "start"` → Initialization
  - `type: "planned"` → Chunk tasks breakdown
  - `type: "chunk_ready"` → Live chunk with questions
  - `type: "completed"` → Final paper summary & tokens used

### D. Timed Exam Simulation Mode
- `POST /api/v1/exam/simulation/start` — Start mock exam session, receives scrubbed public questions.
- `POST /api/v1/exam/simulation/save-answer` — Asynchronously auto-saves selected answer & review flag.
- `POST /api/v1/exam/simulation/submit` — Final submission, computes negative marking & report card.
- `GET /api/v1/exam/simulation/{session_id}/report` — Retrieve report card of past submitted exam.

### E. Instant Practice Drill Mode
- `POST /api/v1/exam/practice/start` — Starts topic drill, returns first question.
- `POST /api/v1/exam/practice/submit-answer` — Sub-10ms answer evaluation with full explanation & streak.
- `POST /api/v1/exam/practice/end` — Finalizes drill and returns summary stats.

### F. Dynamic Custom Exam Builder
- `POST /api/v1/exam/custom/start` — Dynamically generates blueprint and launches custom practice or simulation.

### G. Candidate Authentication & Profile
- `POST /api/v1/auth/register` — Register new candidate with password hashing & JWT token.
- `POST /api/v1/auth/login` — Candidate login with credential verification.
- `POST /api/v1/auth/google` — Google OAuth token authentication & auto-registration.
- `POST /api/v1/auth/forgot-password` — Request 6-digit OTP via email.
- `POST /api/v1/auth/reset-password` — Verify OTP and set new password.
- `GET /api/v1/auth/me` — Fetch currently authenticated candidate profile.
- `PUT /api/v1/user/profile` — Update candidate profile details or password.

### H. Analytics, Dashboard & Review
- `GET /api/v1/user/dashboard` — Aggregated KPIs (tests taken, questions solved, accuracy, streak, subject mastery radar, AI recommendations).
- `GET /api/v1/user/history` — Chronological past test history archive.
- `GET /api/v1/user/review/{session_id}` — Question-by-question comparative review (selected vs correct answer + explanation).

### I. Admin Dashboard & System Monitoring (Feature F13)
*Secured with `ADMIN_API_KEY` via `X-Admin-Key` header, Bearer token, or `?admin_key=` query param.*
- `GET /api/v1/admin/dashboard` — Consolidated platform overview (candidate counts, test activity, target distributions, 7-day token trends, live feed, database health).
- `GET /api/v1/admin/analytics/exams` — Exam popularity, average score, average accuracy, and completion rate breakdown.
- `GET /api/v1/admin/analytics/tokens?days=30` — Granular daily LLM token consumption, estimated USD/INR expenditure, and LangGraph agent node-level breakdowns.
- `GET /api/v1/admin/candidates?page=1&limit=20&search=` — Paginated candidate directory with total tests and overall accuracy.
- `GET /api/v1/admin/sessions/live?limit=25` — Real-time unified stream of recent test simulations and practice drills across all candidates.

### J. Sarkari Safar: Rank Climb Gamification Engine
- `POST /api/v1/rank-climb/start` — Initializes a new 10-question timed speed test round with AI questions.
- `POST /api/v1/rank-climb/answer` — Sub-10ms evaluation with 15s speed bonus, streak multiplier, XP gain/penalty, and rank-up detection.
- `GET /api/v1/rank-climb/summary/{session_id}` — Retrieves completed round report card and net XP change.
- `GET /api/v1/rank-climb/profile` — Retrieves candidate's current XP, Sarkari rank name, badge, and progress toward next rank tier.
- `GET /api/v1/rank-climb/leaderboard` — Returns the global Sarkari Safar leaderboard of top candidates by XP.

---

## 10. Frontend Architecture & Responsive Design System

The frontend is located in `frontend/` and served as a static SPA directly by FastAPI.

### Architecture Highlights:
- **No Node/Webpack Build Step:** Pure ES6+ modules, loads instantly in any browser.
- **Client-Side Hash Router (`router.js`):** Intercepts hash changes (`#/`, `#/dashboard`, `#/history`, `#/review/:id`) and renders components into `#app-outlet`.
- **Global State & Persistence (`storage.js`):** Manages user session, JWT token, target exam, active test state, and theme preferences.

### Mobile & Tablet Responsive Design System:
- **Responsive Layout Tokens (`variables.css` & `base.css`):**
  - `--header-height: 64px`, `--header-height-mobile: 56px`.
  - Minimum touch target: `44px` (`--touch-target-min`).
  - `.grid-4`: 4 columns on desktop, 2 columns on tablet, 1 column on small phones.
  - Safe-area support for iOS notch devices (`env(safe-area-inset-bottom)`).
  - Form input minimum font size `16px` (`1rem`) to prevent iOS Safari auto-zoom.
- **Mobile Slide-Out Navigation Drawer (`components.css` & `app.js`):**
  - Displays hamburger button (`☰`) on screens `< 768px`.
  - Slides out a touch drawer with candidate initial avatar, target exam badge, direct navigation links, and theme toggle.
- **Mobile Bottom-Sheet Question Palette (`simulation-exam.js`):**
  - Solves the mobile exam layout problem by hiding desktop sidebar and providing a `📑 Palette (X/Y)` button in the mobile toolbar.
  - Opens a smooth bottom sheet allowing 1-tap jumping to any question number without cluttering the screen.

---

## 11. Configuration & Environment Variables Reference

File: `.env` (configured at project root)

| Variable | Default Value | Description |
| :--- | :--- | :--- |
| `PORT` | `8888` | Backend server port |
| `HOST` | `0.0.0.0` | Server host binding |
| `DEBUG_MODE` | `true` | Enables verbose terminal logging |
| `LLM_PROVIDER` | `gemini` | `gemini` (Google AI Studio) or `vertexai` (GCP) |
| `GEMINI_API_KEY` | `""` | Google Gemini API Key |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Primary question generator model |
| `GEMINI_MODEL_ROUTER` | `gemini-2.5-flash-lite` | Fast routing and planning model |
| `GEMINI_MODEL_EMBEDDING` | `text-embedding-004` | Vector embeddings model |
| `JWT_SECRET` | *(string)* | Secret key for signing JWT auth tokens |
| `SMTP_HOST` | `smtp.gmail.com` | SMTP host for OTP password reset emails |
| `SMTP_PORT` | `587` | SMTP port (TLS/STARTTLS) |
| `SMTP_USER` | `""` | SMTP sender email address |
| `SMTP_PASSWORD` | `""` | SMTP App password |
| `SMTP_FROM_NAME` | `Gujarat Exam Practice Agent` | Display name on outgoing emails |
| `QDRANT_HOST` | `localhost` | Qdrant vector database host |
| `QDRANT_PORT` | `6333` | Qdrant vector database port |

---

## 12. System Diagnostics, Token Tracking & Logging

- **Token Consumption Tracker (`config/token_tracker.py`):** Automatically logs prompt tokens, completion tokens, and total tokens consumed per LangGraph node into the `token_logs` table.
- **Session Token Summary:** When an exam is submitted, logs formatted metrics to console showing exact token cost breakdown.
- **API Request Middleware:** Logs method, path, HTTP status code, client IP, and execution time in milliseconds for every incoming request.

---

## 13. Quickstart & Execution Guide

### 1. Prerequisites
- Python 3.10 or higher installed.
- Valid Google Gemini API Key.

### 2. Installation
```bash
# Clone or navigate to project directory
cd "c:/Users/aashu.baria/backup/Aashu_Baria/R&D/Exam"

# Install dependencies
pip install -r requirements.txt
```

### 3. Launching the Backend & Web Platform
```bash
python index.py
```
*Server starts on `http://localhost:8888` (or port specified in `.env`).*

### 4. Accessing the Application
- **Web User Interface:** Open `http://localhost:8888/` in any browser.
- **Interactive Swagger API Docs:** Open `http://localhost:8888/docs`
- **ReDoc API Documentation:** Open `http://localhost:8888/redoc`
- **System Health Status:** Open `http://localhost:8888/health`

---
*End of Project Overview Document.*
