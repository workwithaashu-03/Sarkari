# Gujarat Government Exam Practice Agent — API Endpoints Documentation

The FastAPI backend serves as the orchestration and delivery layer for the LangGraph-powered Gujarat State Exam Practice system, supporting both **General Administration/Police Exams** and **Healthcare & Nursing Recruitment Exams**.

---

## Overview of Endpoints

| Method | Endpoint | Description | Mode |
| :--- | :--- | :--- | :--- |
| `GET` | `/health` | Server & Database Health Check | System |
| `GET` | `/api/v1/tokens/usage` | Token Consumption Diagnostics | System |
| `GET` | `/api/v1/blueprints` | List all Supported Gujarat Exams (9 Exams) | Blueprints |
| `GET` | `/api/v1/blueprints/{exam_id}` | Get Full Exam Blueprint & Rules | Blueprints |
| `GET` | `/api/v1/blueprints/{exam_id}/topics` | Get Topic Hierarchy Taxonomy | Blueprints |
| `POST` | `/api/v1/questions/generate` | Batch Question Generation (LangGraph) | Generation |
| `POST` | `/api/v1/questions/generate/stream` | Streaming Chunk Generation (SSE) | Generation |
| `POST` | `/api/v1/exam/simulation/start` | Start Exam Simulation Attempt (Timed) | Simulation (Batch) |
| `POST` | `/api/v1/exam/simulation/save-answer` | Auto-save Candidate Answer | Simulation (Batch) |
| `POST` | `/api/v1/exam/simulation/submit` | Submit Paper & Get Report Card | Simulation (Batch) |
| `GET` | `/api/v1/exam/simulation/{session_id}/report` | Retrieve Completed Exam Report | Simulation (Batch) |
| `POST` | `/api/v1/exam/practice/start` | Start Drill Practice Session | Practice (Drill) |
| `POST` | `/api/v1/exam/practice/submit-answer` | Submit Single Answer (Zero-LLM Latency) | Practice (Drill) |
| `POST` | `/api/v1/exam/practice/end` | Conclude Practice Drill Session | Practice (Drill) |

---

## Supported Gujarat Examinations (9 Exam Tracks)

### A. Gujarat General & Police Tracks
1. `gpsc_class_1_2` — GPSC Class 1 & 2 Combined Competitive Prelims (200 Qs / 200 Marks / -0.33)
2. `gsssb_cce_group_ab` — GSSSB Class-3 CCE Group A & B Prelims (150 Qs / 150 Marks / -0.25)
3. `gpssb_talati` — GPSSB Talati cum Mantri Panchayat Secretary (100 Qs / 100 Marks / -0.30)
4. `gujarat_police_lrd` — Gujarat Police Constable LRD (200 Qs / 200 Marks / -0.25)
5. `tat_tet` — Gujarat Teacher Eligibility & Aptitude Test (150 Qs / 150 Marks / -0.25)

### B. Gujarat Nursing & Healthcare Tracks
6. `gsssb_staff_nurse` — GSSSB / COH Gujarat Staff Nurse Class-3 (200 Qs / 200 Marks / -0.25)
7. `gpssb_fhw_anm` — GPSSB Female Health Worker FHW/ANM Class-3 (200 Qs / 200 Marks / -0.25)
8. `amc_smc_staff_nurse` — Municipal Corporation Staff Nurse AMC/SMC/RMC (100 Qs / 100 Marks / -0.25)
9. `gpsc_nursing_tutor` — GPSC Nursing Tutor / Lecturer Class-2 (300 Qs / 300 Marks / -0.33)

---

## 1. System & Health Endpoints

### 1.1 Health Check
* **Endpoint**: `GET /health`
* **Summary**: Verifies database readiness, Gemini LLM configuration, and loaded blueprints.

#### Response JSON Example
```json
{
  "status": 200,
  "success": true,
  "message": "Service is healthy",
  "data": {
    "status": "healthy",
    "service": "Gujarat Exam Practice Agent Backend",
    "version": "1.0.0",
    "database": "SQLite (WAL Mode)",
    "gemini_configured": true,
    "supported_exams_count": 9
  },
  "error": null
}
```

---

## 2. Exam Blueprint & Syllabus Endpoints

### 2.1 List All Blueprints
* **Endpoint**: `GET /api/v1/blueprints`
* **Summary**: Returns summary metadata for all supported Gujarat state and nursing exams.

#### cURL Example
```bash
curl -X GET http://localhost:8888/api/v1/blueprints
```

---

### 2.2 Get Specific Blueprint
* **Endpoint**: `GET /api/v1/blueprints/{exam_id}`
* **Example for Staff Nurse**: `GET /api/v1/blueprints/gsssb_staff_nurse`
* **Example for FHW / ANM**: `GET /api/v1/blueprints/gpssb_fhw_anm`

#### cURL Example
```bash
curl -X GET http://localhost:8888/api/v1/blueprints/gsssb_staff_nurse
```

---

## 3. Question Generation Endpoints

### 3.1 Streaming Chunk Question Generation (SSE Stream)
* **Endpoint**: `POST /api/v1/questions/generate/stream`
* **Summary**: Streams question chunks live using Server-Sent Events (`text/event-stream`).

#### Request JSON (Staff Nurse Clinical Stream)
```json
{
  "exam_id": "gsssb_staff_nurse",
  "mode": "official",
  "language": "en",
  "difficulty": "medium",
  "chunk_size": 5
}
```

#### SSE Stream Output Sequence
```text
data: {"type": "start", "message": "Planning chunks for gsssb_staff_nurse...", "request_id": "gen_stream_20260818"}

data: {"type": "planned", "total_chunks": 40, "total_questions": 200}

data: {"type": "chunk_ready", "chunk_index": 0, "subject": "Fundamentals of Nursing", "topic": "BMWM 2016 Guidelines", "questions_count": 5, "questions": [...]}

data: {"type": "chunk_ready", "chunk_index": 1, "subject": "Medical-Surgical Nursing", "topic": "Cardiovascular Disorders", "questions_count": 5, "questions": [...]}

data: {"type": "completed", "total_generated": 200, "tokens_used": {"prompt_tokens": 14200, "completion_tokens": 9600, "total_tokens": 23800}}
```

---

## 4. Exam Simulation Mode (Batch Mode)

### 4.1 Start Exam Simulation (Staff Nurse / FHW)
* **Endpoint**: `POST /api/v1/exam/simulation/start`
* **Summary**: Generates the paper, starts countdown timer, and returns questions stripped of correct answers and explanations.

#### Request JSON Example
```json
{
  "user_id": "nurse_101",
  "exam_id": "gsssb_staff_nurse",
  "language": "en",
  "difficulty": "medium",
  "custom_question_count": 10
}
```

#### Response JSON Example
```json
{
  "status": 200,
  "success": true,
  "message": "Exam session started successfully",
  "data": {
    "session_id": "sim_7b9a4c1e8f20",
    "user_id": "nurse_101",
    "exam_id": "gsssb_staff_nurse",
    "title": "GSSSB / COH Gujarat Staff Nurse Class-3 Competitive Examination",
    "total_questions": 10,
    "total_marks": 10.0,
    "duration_minutes": 9,
    "time_limit_seconds": 540,
    "negative_marking": 0.25,
    "started_at": "2026-08-18T11:05:00+05:30",
    "questions": [
      {
        "id": "q_gsss_fund_01",
        "exam_id": "gsssb_staff_nurse",
        "subject": "Fundamentals of Nursing, Ethics & First Aid",
        "topic": "BMWM 2016 Guidelines",
        "difficulty": "medium",
        "language": "en",
        "marks": 1.0,
        "negative_marks": 0.25,
        "question_text": "According to Biomedical Waste Management (BMWM 2016) Rules, which color-coded bin is used for disposing human anatomical waste and placenta?",
        "options": [
          {"id": "A", "text": "Yellow"},
          {"id": "B", "text": "Red"},
          {"id": "C", "text": "Blue"},
          {"id": "D", "text": "White (Puncture-proof)"}
        ]
      }
    ]
  }
}
```

#### cURL Example
```bash
curl -X POST http://localhost:8888/api/v1/exam/simulation/start \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "nurse_101",
    "exam_id": "gsssb_staff_nurse",
    "language": "en",
    "difficulty": "medium",
    "custom_question_count": 10
  }'
```

---

### 4.2 Auto-Save Candidate Answer
* **Endpoint**: `POST /api/v1/exam/simulation/save-answer`

#### Request JSON Example
```json
{
  "session_id": "sim_7b9a4c1e8f20",
  "question_id": "q_gsss_fund_01",
  "selected_option_id": "A",
  "time_spent_seconds": 18,
  "is_marked_for_review": false
}
```

---

### 4.3 Submit Exam Paper (Grading with Negative Marking)
* **Endpoint**: `POST /api/v1/exam/simulation/submit`
* **Summary**: Applies negative marking (-0.25 for Staff Nurse/FHW, -0.33 for GPSC Tutor) and returns the full report card with pre-generated explanations. Zero LLM round-trips!

#### Request JSON Example
```json
{
  "session_id": "sim_7b9a4c1e8f20",
  "answers": {
    "q_gsss_fund_01": "A",
    "q_gsss_meds_02": "B"
  }
}
```

---

## 5. Drill / Practice Mode (Immediate Per-Question Feedback)

### 5.1 Start Practice Drill on Gujarat Schemes (FHW / ANM)
* **Endpoint**: `POST /api/v1/exam/practice/start`

#### Request JSON Example
```json
{
  "user_id": "fhw_student_01",
  "exam_id": "gpssb_fhw_anm",
  "subject": "Gujarat State Flagship Health Welfare Schemes",
  "topic": "PMJAY-MAA Yojana",
  "difficulty": "medium",
  "language": "gu",
  "question_count": 5
}
```

---

### 5.2 Submit Practice Answer (Instant Feedback < 10ms)
* **Endpoint**: `POST /api/v1/exam/practice/submit-answer`

#### Request JSON Example
```json
{
  "session_id": "prac_8d2e1a9f3c70",
  "question_id": "q_gpss_pmja_01",
  "selected_option_id": "A",
  "time_spent_seconds": 12
}
```

#### Response JSON Example
```json
{
  "status": 200,
  "success": true,
  "message": "Answer evaluated",
  "data": {
    "session_id": "prac_8d2e1a9f3c70",
    "question_id": "q_gpss_pmja_01",
    "is_correct": true,
    "selected_option_id": "A",
    "correct_option_id": "A",
    "explanation": "ગુજરાત સરકાર દ્વારા આયુષ્માન ભારત PMJAY સાથે મા-યોજનાને જોડીને કેશલેસ સારવારની મર્યાદા વાર્ષિક કુટુંબ દીઠ વધારીને ₹ ૧૦ લાખ કરવામાં આવી છે.",
    "running_score": 1.0,
    "current_streak": 1,
    "total_attempted": 1,
    "correct_count": 1,
    "wrong_count": 0,
    "accuracy_percentage": 100.0,
    "next_question": {
      "id": "q_gpss_uip_02",
      "question_text": "સગર્ભાવસ્થા દરમિયાન થતા 'ઝેરી કંપવા' (Eclampsia) ના દર્દી માટે કઈ દવા 'ડ્રગ ઓફ ચોઈસ' ગણાય છે?",
      "options": [...]
    },
    "is_session_completed": false
  }
}
```
