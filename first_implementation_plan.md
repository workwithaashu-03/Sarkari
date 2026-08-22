# Gujarat Government Exam Practice Backend — Architecture & Implementation Plan

A production-grade, LangGraph-orchestrated, Gemini-powered FastAPI backend for generating and evaluating Gujarat State Government Exam question sets (GPSC, GSSSB CCE, GPSSB Talati, Gujarat Police Constable, TET/TAT).

This design follows the architectural patterns established in **BizzMind** (FastAPI service layers, LangGraph orchestration, clean Pydantic schemas, session storage, token tracking, and structured logging) while addressing the domain and delivery requirements outlined in `First_Plan.md` and `plan.txt`.

---

## 1. Executive Summary & Design Highlights

### Core Problem & Key Insights
1. **Scale & Token Limits in Generation**: Full-length mock papers (100–200 questions) cannot be generated reliably in a single monolithic prompt due to LLM context limits, latency spikes, and failure blast radius. Question generation **must be chunked and parallelized** using LangGraph's `Send` Map-Reduce pattern (e.g., 5–10 questions per worker chunk).
2. **Two Delivery Modes, One Backend Engine**:
   - **Exam Simulation Mode (Batch Mode)**: Real exam experience. Countdown timer, exam-accurate negative marking (-0.25 / -0.3), buffer answers until full paper submission, full report card with explanations revealed only after submission.
   - **Drill / Practice Mode (Immediate Feedback)**: Skill-building experience. Candidate answers question by question; immediate correctness and explanation delivered per question with running score.
3. **Zero-LLM Instant Grading**: Explanations and answer keys are pre-generated during question creation. Grading and feedback in both modes are resolved locally in milliseconds with **zero additional LLM calls**, minimizing latency and API costs.
4. **Exam-Blueprint Aware**: Syllabi, subject weights, marks, negative marking, and allowed languages are versioned data objects, not hardcoded prompt constants.

---

## 2. System Architecture & Directory Layout

Following the clean modular structure of **BizzMind**:

```
Exam/
├── .env.example
├── .env                             # Environment config (API keys, ports, models)
├── constants.py                     # Centralized constants, models, temperature, timeouts
├── index.py                         # FastAPI server launcher, middleware, uvicorn config
├── Route.py                         # Central API router, lifespan manager, graph cache
├── requirements.txt                 # Production dependencies
├── endpoints.md                     # Comprehensive API documentation with cURL examples
│
├── config/                          # Infrastructure & Services
│   ├── __init__.py
│   ├── logger.py                    # Structured logging (patterned after aichat_logger)
│   ├── database.py                  # Async SQLite / Postgres storage engine
│   ├── session_store.py             # Exam and Practice session state management
│   ├── token_tracker.py             # Token consumption analytics per node/request
│   ├── memory.py                    # LangGraph short-term memory checkpointer
│   └── blueprint_store.py           # Sourced & versioned exam blueprints
│
├── model/                           # Data Schemas & Pydantic Models
│   ├── __init__.py
│   ├── schema.py                    # API request/response contracts (StandardResponse, etc.)
│   ├── blueprint_schema.py          # Exam syllabus, subject weights, rules
│   └── question_schema.py           # MCQ models, options, chunk formats, grading models
│
├── api/                             # Domain Engines & AI Agents
│   ├── __init__.py
│   ├── Blueprint_Manager/           # Exam Blueprints & Syllabus Resolution
│   │   ├── __init__.py
│   │   ├── service.py               # Blueprint query, allocation planner, validation
│   │   └── data/                    # Versioned blueprint definitions
│   │       ├── gpsc_class_1_2.json
│   │       ├── gsssb_cce_group_ab.json
│   │       ├── gpssb_talati.json
│   │       ├── gujarat_police_lrd.json
│   │       └── tat_tet.json
│   │
│   ├── Question_Generator_Agent/    # LangGraph Multi-Agent Generation Graph
│   │   ├── __init__.py
│   │   ├── state.py                 # Graph states (Send API chunks, worker & reducer states)
│   │   ├── agent.py                 # LangGraph Map-Reduce: Planner -> Workers -> Verifier -> Reducer
│   │   ├── prompt.py                # Prompts with Bloom's taxonomy & Gujarati/Hindi registers
│   │   └── tools.py                 # Fact-check, syllabus grounding, and deduplication tools
│   │
│   ├── Exam_Engine/                 # Core Evaluation & Delivery Logic
│   │   ├── __init__.py
│   │   ├── simulation_service.py    # Batch exam mode: buffer, timer, negative marking, report card
│   │   └── practice_service.py      # Practice drill mode: per-question instant evaluation
│   │
│   └── Knowledge_RAG/               # Vector grounding & PYQ corpus
│       ├── __init__.py
│       ├── qdrant_client.py         # Qdrant client with local fallback
│       └── ingestion.py             # Syllabus and PYQ ingestion utilities
│
└── Docs/
    ├── First_Plan.md
    └── plan.txt
```

---

## 3. Detailed Component Architecture

### A. Question Generation Agent (LangGraph Map-Reduce Fan-out)

Generating 100–200 questions sequentially causes high latency and timeout risks. We implement a **Map-Reduce Graph** using LangGraph's dynamic `Send` API:

```mermaid
flowchart TD
    Start([Start Generation Request]) --> Validate[1. Validate & Load Blueprint]
    Validate --> Planner[2. Chunk Planner Node<br/>Splits target into chunk tasks of 5-10 Qs]
    
    Planner -->|Send chunk task 1| W1[Topic Worker 1<br/>Gemini 2.5 Flash]
    Planner -->|Send chunk task 2| W2[Topic Worker 2<br/>Gemini 2.5 Flash]
    Planner -->|Send chunk task N| WN[Topic Worker N<br/>Gemini 2.5 Flash]
    
    W1 --> V1[Fact-check & Guardrail Verifier]
    W2 --> V2[Fact-check & Guardrail Verifier]
    WN --> VN[Fact-check & Guardrail Verifier]
    
    V1 --> Reducer[3. Chunk Reducer & Question Bank Merger]
    V2 --> Reducer
    VN --> Reducer
    
    Reducer --> Store[(Persist in SQLite/Postgres)]
    Store --> Output([Deliver via SSE Stream or Complete Response])
```

#### Key Elements of Generation:
- **Chunk Size**: Configurable (default 5 questions per chunk for streaming delivery; 10 for batch).
- **Strict Structured JSON Schema**: Gemini returns structured Pydantic objects for every question:
  ```json
  {
    "id": "q_gpsc_hist_001",
    "subject": "Gujarat History",
    "topic": "Solanki Dynasty",
    "difficulty": "medium",
    "marks": 1.0,
    "negative_marks": 0.25,
    "language": "gu",
    "question_text": "પાટણના રાણકી વાવનું નિર્માણ કોણે કરાવ્યું હતું?",
    "options": [
      {"id": "A", "text": "રાણી ઉદયમતિ"},
      {"id": "B", "text": "મીનળદેવી"},
      {"id": "C", "text": "નાયકી દેવી"},
      {"id": "D", "text": "અનુપમા દેવી"}
    ],
    "correct_option_id": "A",
    "explanation": "રાણકી વાવનું નિર્માણ 11મી સદીમાં સોલંકી વંશના રાજા ભીમદેવ પહેલાની યાદમાં તેમની પત્ની રાણી ઉદયમતિ દ્વારા કરાવવામાં આવ્યું હતું. 2014માં તેને યુનેસ્કો વર્લ્ડ હેરિટેજ સાઇટ જાહેર કરવામાં આવી હતી.",
    "bloom_taxonomy_level": "recall"
  }
  ```
- **Language Registers**: Native Gujarati, Hindi, and English prompts with domain glossaries (avoiding direct translation artifacts).

---

### B. Dual Delivery Mode Engine

```mermaid
flowchart LR
    subgraph Mode1 [Exam Simulation Mode - Batch]
        A1[Start Exam Session] --> A2[Receive All Questions<br/>No answers / No explanations]
        A2 --> A3[User Answers Buffered & Auto-saved]
        A3 --> A4[Full Paper Submit]
        A4 --> A5[Local Instant Grading<br/>Negative Marking Applied<br/>Full Report Card with Explanations]
    end

    subgraph Mode2 [Drill / Practice Mode - Immediate]
        B1[Start Drill Session] --> B2[Receive Question Chunk]
        B2 --> B3[Submit Single Answer]
        B3 --> B4[Instant Local Evaluation<br/>Zero LLM Call<br/>Right/Wrong + Detailed Explanation]
        B4 --> B5[Next Question & Running Stats]
    end
```

1. **Exam Simulation Mode**:
   - Strips `correct_option_id` and `explanation` when returning questions to the client.
   - Maintains session state (time remaining, answers buffer, flagged questions).
   - On submission: grades answers deterministically against pre-stored data, calculates subject breakdown, accuracy, and marks with exam-specific negative marking rules.

2. **Drill / Practice Mode**:
   - Delivers questions progressively.
   - On `POST /exam/practice/submit-answer`, compares `selected_option_id` against the stored `correct_option_id`, returns boolean status, correct option, and pre-generated explanation in **< 10ms**.
   - Updates session running accuracy, streak, and topic mastery.

---

## 4. API Endpoints Specification

### 1. Blueprint & Metadata Endpoints
- `GET /api/v1/blueprints` — List all supported Gujarat state exams with summary info.
- `GET /api/v1/blueprints/{exam_id}` — Get complete exam blueprint (subjects, official marks, negative marking rule, time limit, languages, topic hierarchy).
- `GET /api/v1/blueprints/{exam_id}/topics` — Get syllabus taxonomy for secure dropdown selection.

### 2. Question Generation Endpoints
- `POST /api/v1/questions/generate/stream` (SSE Stream) — Chunked question generation streaming chunks (`chunk_ready`, `progress`, `completed`).
- `POST /api/v1/questions/generate` — Non-streaming generation endpoint returning complete structured question paper.

### 3. Exam Simulation Mode Endpoints
- `POST /api/v1/exam/simulation/start` — Start a mock exam attempt. Returns public question paper (without answers/explanations), session ID, and duration.
- `POST /api/v1/exam/simulation/save-answer` — Progressive auto-save of user's selected answers during the test.
- `POST /api/v1/exam/simulation/submit` — Final exam submission. Computes negative marking and returns complete report card with answer key and explanations.
- `GET /api/v1/exam/simulation/{session_id}/report` — Retrieve previously submitted exam report.

### 4. Practice / Drill Mode Endpoints
- `POST /api/v1/exam/practice/start` — Start a practice drill for specific subject/topic/difficulty.
- `POST /api/v1/exam/practice/submit-answer` — Instant evaluation of a single question (returns right/wrong, correct answer, pre-generated explanation, running score).
- `POST /api/v1/exam/practice/end` — Conclude drill session and get final mastery summary.

### 5. Diagnostics & System
- `GET /health` — Health check (DB, Gemini API status).
- `GET /api/v1/tokens/usage` — Token usage diagnostics per session/model.

---

## 5. Proposed Code Changes & File Map

### Core Configuration & Entry Points
#### [NEW] [constants.py](file:///c:/Users/aashu.baria/backup/Aashu_Baria/R&D/Exam/constants.py)
Central environment variables, Gemini model tiers (`gemini-2.5-flash`, `gemini-2.5-flash-lite`), default timeouts, chunk sizes (5–10), DB path, negative marking constants, and exam IDs.

#### [NEW] [index.py](file:///c:/Users/aashu.baria/backup/Aashu_Baria/R&D/Exam/index.py)
Uvicorn application runner, port configuration, payload size middleware (50MB), server header sanitization, CORS middleware.

#### [NEW] [Route.py](file:///c:/Users/aashu.baria/backup/Aashu_Baria/R&D/Exam/Route.py)
Central FastAPI router with lifespan management, in-memory graph cache, SSE streaming handlers, and endpoint routing.

#### [NEW] [requirements.txt](file:///c:/Users/aashu.baria/backup/Aashu_Baria/R&D/Exam/requirements.txt)
FastAPI, uvicorn, pydantic, langchain, langchain-google-genai, langgraph, aiosqlite, python-dotenv, qdrant-client.

#### [NEW] [endpoints.md](file:///c:/Users/aashu.baria/backup/Aashu_Baria/R&D/Exam/endpoints.md)
Complete API guide matching BizzMind's style: endpoint signatures, request/response JSON schemas, SSE formats, and copy-pasteable cURL commands.

---

### Config & Infrastructure Layer
#### [NEW] [config/logger.py](file:///c:/Users/aashu.baria/backup/Aashu_Baria/R&D/Exam/config/logger.py)
Structured async logger tracking request IDs, latencies, node executions, and errors.

#### [NEW] [config/database.py](file:///c:/Users/aashu.baria/backup/Aashu_Baria/R&D/Exam/config/database.py)
Async SQLite database manager with tables: `exam_blueprints`, `question_bank`, `exam_sessions`, `practice_sessions`, `token_logs`.

#### [NEW] [config/session_store.py](file:///c:/Users/aashu.baria/backup/Aashu_Baria/R&D/Exam/config/session_store.py)
CRUD for exam simulation sessions and drill practice sessions.

#### [NEW] [config/token_tracker.py](file:///c:/Users/aashu.baria/backup/Aashu_Baria/R&D/Exam/config/token_tracker.py)
Token usage extractor for LangGraph nodes and Gemini API calls.

#### [NEW] [config/memory.py](file:///c:/Users/aashu.baria/backup/Aashu_Baria/R&D/Exam/config/memory.py)
MemorySaver checkpointer for LangGraph agent states.

---

### Data Models & Schemas Layer
#### [NEW] [model/schema.py](file:///c:/Users/aashu.baria/backup/Aashu_Baria/R&D/Exam/model/schema.py)
Standard API envelope `StandardResponse`, session creation models, token diagnostic models.

#### [NEW] [model/blueprint_schema.py](file:///c:/Users/aashu.baria/backup/Aashu_Baria/R&D/Exam/model/blueprint_schema.py)
Pydantic schemas for `ExamBlueprint`, `SubjectWeight`, `TopicNode`, `ExamRuleConfig`.

#### [NEW] [model/question_schema.py](file:///c:/Users/aashu.baria/backup/Aashu_Baria/R&D/Exam/model/question_schema.py)
Pydantic schemas for `QuestionOption`, `MCQQuestion`, `PublicQuestion` (safe view without answer), `QuestionChunk`, `ExamSubmitRequest`, `ExamReportCard`, `PracticeAnswerRequest`, `PracticeAnswerResponse`.

---

### AI Agents & Domain Logic
#### [NEW] [api/Blueprint_Manager/service.py](file:///c:/Users/aashu.baria/backup/Aashu_Baria/R&D/Exam/api/Blueprint_Manager/service.py)
Syllabus and blueprint resolution for GPSC, GSSSB CCE (Group A & B), Talati, Police Constable, TET/TAT.

#### [NEW] [api/Blueprint_Manager/data/*.json](file:///c:/Users/aashu.baria/backup/Aashu_Baria/R&D/Exam/api/Blueprint_Manager/data/)
Versioned JSON blueprint data files for official exam patterns.

#### [NEW] [api/Question_Generator_Agent/state.py](file:///c:/Users/aashu.baria/backup/Aashu_Baria/R&D/Exam/api/Question_Generator_Agent/state.py)
LangGraph state definitions for map-reduce chunks, topic worker tasks, and aggregated question sets.

#### [NEW] [api/Question_Generator_Agent/prompt.py](file:///c:/Users/aashu.baria/backup/Aashu_Baria/R&D/Exam/api/Question_Generator_Agent/prompt.py)
System prompts with Bloom's taxonomy guidelines, multilingual exam registers (Gujarati, Hindi, English), and distractor quality rules.

#### [NEW] [api/Question_Generator_Agent/tools.py](file:///c:/Users/aashu.baria/backup/Aashu_Baria/R&D/Exam/api/Question_Generator_Agent/tools.py)
Grounding retrieval tool, duplicate detection tool, and factual verifier.

#### [NEW] [api/Question_Generator_Agent/agent.py](file:///c:/Users/aashu.baria/backup/Aashu_Baria/R&D/Exam/api/Question_Generator_Agent/agent.py)
LangGraph StateGraph workflow: Planner -> Topic Workers (Fan-out via `Send`) -> Verifier -> Chunk Reducer.

#### [NEW] [api/Exam_Engine/simulation_service.py](file:///c:/Users/aashu.baria/backup/Aashu_Baria/R&D/Exam/api/Exam_Engine/simulation_service.py)
Full paper simulation logic: answer buffering, score calculation, negative marking, subject breakdown, and report card generator.

#### [NEW] [api/Exam_Engine/practice_service.py](file:///c:/Users/aashu.baria/backup/Aashu_Baria/R&D/Exam/api/Exam_Engine/practice_service.py)
Immediate feedback drill logic: per-question verification against pre-generated answers, instant explanation delivery, streak/score tracker.

#### [NEW] [api/Knowledge_RAG/qdrant_client.py](file:///c:/Users/aashu.baria/backup/Aashu_Baria/R&D/Exam/api/Knowledge_RAG/qdrant_client.py)
Qdrant vector store interface with local SQLite vector/keyword fallback for seamless local execution.

---

## 6. Verification Plan

### Automated Tests & Verification
1. **API Endpoints Unit & Integration Testing**:
   - `test_blueprints.py`: Test retrieving exam blueprints (GPSC, GSSSB, Talati, Police, TET/TAT).
   - `test_generator_graph.py`: Test LangGraph planner and chunk workers generating structured MCQ questions with pre-generated explanations.
   - `test_simulation_mode.py`: Test starting an exam, buffering answers, submitting, and verifying exact negative marking calculations (e.g. 10 correct, 4 wrong with -0.25 -> 9.0 marks).
   - `test_practice_mode.py`: Test per-question drill answering, verifying < 20ms response time (zero LLM call) and explanation accuracy.
2. **Server Execution & Verification**:
   - Launch FastAPI server with `python index.py`.
   - Execute cURL commands against all major endpoints and verify response status and schemas.
