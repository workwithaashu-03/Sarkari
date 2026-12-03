# Route.py
# Central FastAPI router for the SarkariAI Backend.

from __future__ import annotations

import sys
import os
import json
import asyncio
import traceback
from datetime import datetime, timezone, timedelta
from typing import Any, AsyncGenerator, Dict, List, Optional
from contextlib import asynccontextmanager

# Ensure project root is in sys.path
_ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _ROOT_DIR)

# Automatically sync official logo.svg to frontend/logo.svg
try:
    import shutil
    _src_logo = os.path.join(_ROOT_DIR, "logo.svg")
    _dest_logo = os.path.join(_ROOT_DIR, "frontend", "logo.svg")
    if os.path.exists(_src_logo) and os.path.exists(os.path.join(_ROOT_DIR, "frontend")):
        shutil.copyfile(_src_logo, _dest_logo)
except Exception:
    pass

from fastapi import FastAPI, HTTPException, Request, Query, Path, Body
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware

import time
import uuid
from constants import (
    PORT,
    DEBUG_MODE,
    GEMINI_MODEL,
    GEMINI_API_KEY,
    SUPPORTED_EXAMS,
)
from config.logger import logger, log_event, log_api_call
from config.database import init_database
from config.blueprint_store import load_all_blueprints
from config.token_tracker import get_token_summary
from model.schema import StandardResponse, HealthResponse
from model.blueprint_schema import ExamBlueprint, BlueprintSummary
from model.question_schema import (
    GenerateQuestionsRequest,
    GenerateQuestionsResponse,
    ExamStartRequest,
    ExamSessionStartResponse,
    ExamSaveAnswerRequest,
    ExamPauseRequest,
    ExamSubmitRequest,
    ExamReportCard,
    PracticeStartRequest,
    PracticeSessionStartResponse,
    PracticeAnswerRequest,
    PracticeAnswerResponse,
    PracticeEndResponse,
    CustomExamStartRequest,
)
from agent.Blueprint_Manager.service import blueprint_service
from agent.Question_Generator_Agent.agent import get_generator_graph
from agent.Exam_Engine.simulation_service import simulation_service
from agent.Exam_Engine.practice_service import practice_service
from config.auth_security import verify_jwt_token, validate_jwt_secret_strength
from model.user_schema import (
    UserRegisterRequest,
    UserLoginRequest,
    GoogleAuthRequest,
    ForgotPasswordRequest,
    ResetPasswordRequest,
    UserProfile,
    UserProfileUpdateRequest,
    UserAuthResponse,
    UserDashboardResponse,
    RecentSessionSummary,
    SessionReviewResponse,
)
from agent.User_Engine.service import user_service
from model.admin_schema import (
    AdminDashboardResponse,
    ExamPopularityStats,
    AdminTokenCostAnalytics,
    PaginatedCandidatesResponse,
    AdminLiveSessionFeed,
    AdminCandidateDetailResponse,
    AdminSessionInspectionResponse,
    AdminResetPasswordRequest,
    AdminUpdateTargetExamRequest,
)
from agent.Admin_Engine.service import admin_service
from model.rank_climb_schema import (
    UserXPProfile,
    RankClimbStartRequest,
    RankClimbStartResponse,
    RankClimbAnswerRequest,
    RankClimbAnswerResponse,
    RankClimbEndResponse,
    RankClimbLeaderboardResponse,
)
from agent.Rank_Climb_Engine.service import rank_climb_service

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  LIFESPAN CONTEXT (Startup & Shutdown)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Initializing Gujarat Exam Practice Agent backend services...")
    try:
        # 1. Validate JWT secret security posture
        validate_jwt_secret_strength()
        # 2. Initialize Database & table schema migrations
        await init_database()
        # 3. Pre-load exam blueprints
        load_all_blueprints()
        # 4. Pre-warm LangGraph generator graph
        get_generator_graph()
        logger.info("Backend services successfully started and pre-warmed.")
    except Exception as e:
        logger.error(f"Startup initialization failed: {e}\n{traceback.format_exc()}")
    yield
    logger.info("Shutting down SarkariAI backend...")

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  FASTAPI APPLICATION SETUP
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

app = FastAPI(
    title="SarkariAI — Gujarat Sarkari Exam Practice API",
    description="Production-grade, LangGraph-orchestrated AI backend powering SarkariAI — generating and evaluating Gujarat State Exam papers (GPSC, GSSSB CCE, GPSSB Talati, Gujarat Police, TET/TAT). Built by Aashu Baria.",
    version="1.0.0",
    lifespan=lifespan
)

# Explicit Whitelisted CORS Origins
CORS_ALLOWED_ORIGINS = [
    "http://localhost:8888",
    "http://127.0.0.1:8888",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
]
env_cors = os.getenv("ALLOWED_ORIGINS")
if env_cors:
    if env_cors.strip() == "*":
        CORS_ALLOWED_ORIGINS = ["*"]
    else:
        CORS_ALLOWED_ORIGINS.extend([o.strip() for o in env_cors.split(",") if o.strip()])

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ALLOWED_ORIGINS,
    allow_credentials=False if CORS_ALLOWED_ORIGINS == ["*"] else True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API Request Logging Middleware
@app.middleware("http")
async def log_requests_middleware(request: Request, call_next):
    start_time = time.perf_counter()
    client_ip = request.client.host if request.client else "127.0.0.1"
    
    # Process request
    response = await call_next(request)
    duration_ms = (time.perf_counter() - start_time) * 1000.0
    
    # Print formatted API log
    log_api_call(
        method=request.method,
        path=request.url.path,
        status_code=response.status_code,
        duration_ms=duration_ms,
        client_ip=client_ip
    )
    return response

def verify_admin_access(request: Request) -> bool:
    """
    Verifies that the incoming request has valid ADMIN_API_KEY authorization.
    Accepts key via X-Admin-Key header, Authorization Bearer token, or ?admin_key query parameter.
    """
    from constants import ADMIN_API_KEY
    x_key = request.headers.get("X-Admin-Key")
    auth_header = request.headers.get("Authorization")
    query_key = request.query_params.get("admin_key")

    provided_key = None
    if x_key:
        provided_key = x_key.strip()
    elif auth_header and auth_header.startswith("Bearer "):
        token_candidate = auth_header.split(" ")[1].strip()
        if token_candidate == ADMIN_API_KEY:
            provided_key = token_candidate
    elif query_key:
        provided_key = query_key.strip()

    if not provided_key or provided_key != ADMIN_API_KEY:
        raise HTTPException(
            status_code=403,
            detail="Forbidden: Invalid or missing Admin API Key. Provide via X-Admin-Key header, Bearer token, or ?admin_key= parameter."
        )
    return True


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  SYSTEM & HEALTH
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@app.get("/health", response_model=StandardResponse[HealthResponse], tags=["System"])
async def health_check():
    """Health check verifying database and LLM status."""
    summaries = blueprint_service.get_all_summaries()
    health_data = HealthResponse(
        status="healthy",
        service="Gujarat Exam Practice Agent Backend",
        version="1.0.0",
        database="SQLite (WAL Mode)",
        gemini_configured=bool(GEMINI_API_KEY),
        supported_exams_count=len(summaries)
    )
    return StandardResponse(status=200, message="Service is healthy", data=health_data)

@app.get("/api/v1/tokens/usage", response_model=StandardResponse[Dict[str, Any]], tags=["Diagnostics"])
async def get_token_diagnostics(request: Request, session_id: Optional[str] = Query(None, description="Optional session filter")):
    """Retrieves aggregated token metrics and diagnostics (Admin authorization required)."""
    verify_admin_access(request)
    summary = await get_token_summary(session_id)
    return StandardResponse(status=200, message="Token summary retrieved", data=summary)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  BLUEPRINTS & SYLLABUS APIS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@app.get("/api/v1/blueprints", response_model=StandardResponse[List[BlueprintSummary]], tags=["Blueprints"])
async def list_exam_blueprints():
    """Lists all available Gujarat exam blueprints (GPSC, GSSSB CCE, Talati, Police, TET/TAT)."""
    summaries = blueprint_service.get_all_summaries()
    return StandardResponse(status=200, message=f"Retrieved {len(summaries)} exam blueprints", data=summaries)

@app.get("/api/v1/blueprints/{exam_id}", response_model=StandardResponse[ExamBlueprint], tags=["Blueprints"])
async def get_exam_blueprint(exam_id: str = Path(..., description="Unique exam identifier")):
    """Fetches detailed syllabus, subject weights, duration, and rules for a specific exam."""
    bp = blueprint_service.get_blueprint_by_id(exam_id)
    if not bp:
        raise HTTPException(status_code=404, detail=f"Blueprint for exam '{exam_id}' not found.")
    return StandardResponse(status=200, message="Blueprint retrieved", data=bp)

@app.get("/api/v1/blueprints/{exam_id}/topics", response_model=StandardResponse[Dict[str, Any]], tags=["Blueprints"])
async def get_exam_topic_hierarchy(exam_id: str = Path(..., description="Unique exam identifier")):
    """Returns the full hierarchical topic tree for dropdown selection."""
    taxonomy = blueprint_service.get_topics_for_exam(exam_id)
    if not taxonomy:
        raise HTTPException(status_code=404, detail=f"Exam '{exam_id}' not found.")
    return StandardResponse(status=200, message="Topic taxonomy retrieved", data=taxonomy)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  QUESTION GENERATION APIS (Batch & SSE Streaming)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@app.post("/api/v1/questions/generate", response_model=StandardResponse[GenerateQuestionsResponse], tags=["Question Generation"])
async def generate_questions_batch(request: GenerateQuestionsRequest):
    """
    Non-streaming endpoint to generate structured questions using LangGraph Map-Reduce fan-out.
    """
    try:
        graph = get_generator_graph()
        req_id = f"gen_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}"

        initial_state = {
            "exam_id": request.exam_id,
            "mode": request.mode,
            "language": request.language,
            "difficulty": request.difficulty,
            "total_questions": request.total_questions,
            "chunk_size": request.chunk_size,
            "subject_overrides": request.subject_overrides,
            "request_id": req_id,
            "chunk_tasks": [],
            "worker_outputs": [],
            "final_questions": [],
            "total_generated": 0,
            "tokens_used": {},
            "error": None
        }

        result = await graph.ainvoke(initial_state, config={"configurable": {"thread_id": req_id}})
        questions = result.get("final_questions", [])
        worker_outputs = result.get("worker_outputs", [])

        resp_data = GenerateQuestionsResponse(
            exam_id=request.exam_id,
            language=request.language,
            total_generated=len(questions),
            chunks_count=len(worker_outputs),
            questions=questions
        )
        return StandardResponse(status=200, message="Questions generated successfully", data=resp_data)
    except Exception as e:
        logger.error(f"Batch generation error: {e}\n{traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/v1/questions/generate/stream", tags=["Question Generation"])
async def generate_questions_stream(request: GenerateQuestionsRequest):
    """
    Streams question chunks incrementally via Server-Sent Events (SSE).
    Each completed topic worker chunk is emitted live as `type: chunk_ready`.
    """
    async def sse_event_generator() -> AsyncGenerator[str, None]:
        req_id = f"gen_stream_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}"
        try:
            # 1. Emit start event
            yield f"data: {json.dumps({'type': 'start', 'message': f'Planning chunks for {request.exam_id}...', 'request_id': req_id})}\n\n"
            
            # Plan allocation chunks
            tasks = blueprint_service.create_question_allocation_plan(
                exam_id=request.exam_id,
                mode=request.mode,
                target_total_questions=request.total_questions,
                subject_overrides=request.subject_overrides,
                language=request.language,
                difficulty=request.difficulty,
                chunk_size=request.chunk_size,
            )

            total_chunks = len(tasks)
            yield f"data: {json.dumps({'type': 'planned', 'total_chunks': total_chunks, 'total_questions': sum(t['count'] for t in tasks)})}\n\n"

            # Execute graph
            graph = get_generator_graph()
            initial_state = {
                "exam_id": request.exam_id,
                "mode": request.mode,
                "language": request.language,
                "difficulty": request.difficulty,
                "total_questions": request.total_questions,
                "chunk_size": request.chunk_size,
                "subject_overrides": request.subject_overrides,
                "request_id": req_id,
                "chunk_tasks": tasks,
                "worker_outputs": [],
                "final_questions": [],
                "total_generated": 0,
                "tokens_used": {},
                "error": None
            }

            # Stream graph node outputs
            accumulated_questions = []
            async for event in graph.astream(initial_state, config={"configurable": {"thread_id": req_id}}):
                for node_name, node_output in event.items():
                    if node_name == "topic_worker_node":
                        outputs = node_output.get("worker_outputs", [])
                        for out in outputs:
                            yield f"data: {json.dumps({'type': 'chunk_ready', 'chunk_index': out['chunk_index'], 'subject': out['subject'], 'topic': out['topic'], 'questions_count': len(out['questions']), 'questions': out['questions']}, ensure_ascii=False)}\n\n"
                    elif node_name == "reducer_node":
                        accumulated_questions = node_output.get("final_questions", [])
                        tokens_used = node_output.get("tokens_used", {})
                        yield f"data: {json.dumps({'type': 'completed', 'total_generated': len(accumulated_questions), 'tokens_used': tokens_used})}\n\n"

        except Exception as e:
            logger.error(f"SSE stream error: {e}\n{traceback.format_exc()}")
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

    return StreamingResponse(sse_event_generator(), media_type="text/event-stream")

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  EXAM SIMULATION MODE APIS (Batch Mode: Full Paper Attempt)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@app.post("/api/v1/exam/simulation/start", response_model=StandardResponse[ExamSessionStartResponse], tags=["Exam Simulation Mode"])
async def start_exam_simulation(request: ExamStartRequest):
    """
    Starts a timed mock exam simulation attempt.
    Delivers safe questions (answers and explanations hidden) and initializes the countdown session.
    """
    try:
        session_data = await simulation_service.start_exam(request)
        return StandardResponse(status=200, message="Exam session started successfully", data=session_data)
    except Exception as e:
        logger.error(f"Failed to start exam simulation: {e}\n{traceback.format_exc()}")
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/v1/exam/simulation/save-answer", response_model=StandardResponse[Dict[str, Any]], tags=["Exam Simulation Mode"])
async def save_exam_answer(request: ExamSaveAnswerRequest):
    """
    Auto-saves a single selected answer during an active exam attempt without revealing correctness.
    """
    try:
        res = await simulation_service.save_answer(request)
        return StandardResponse(status=200, message="Answer saved", data=res)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/v1/exam/simulation/submit", response_model=StandardResponse[ExamReportCard], tags=["Exam Simulation Mode"])
async def submit_exam_paper(request: ExamSubmitRequest):
    """
    Final exam submission.
    Applies exam-accurate negative marking, computes subject breakdowns, and returns the full report card with pre-generated explanations.
    """
    try:
        report = await simulation_service.submit_exam(request)
        return StandardResponse(status=200, message="Exam evaluated successfully", data=report)
    except Exception as e:
        logger.error(f"Exam submission error: {e}\n{traceback.format_exc()}")
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/v1/exam/simulation/{session_id}/report", response_model=StandardResponse[ExamReportCard], tags=["Exam Simulation Mode"])
async def get_exam_report_card(session_id: str = Path(..., description="Submitted exam session ID")):
    """Retrieves the report card for an already submitted exam session."""
    report = await simulation_service.get_report(session_id)
    if not report:
        raise HTTPException(status_code=404, detail="Exam report not found or session not submitted.")
    return StandardResponse(status=200, message="Report card retrieved", data=report)

@app.get("/api/v1/exam/simulation/{session_id}/resume", response_model=StandardResponse[Dict[str, Any]], tags=["Exam Simulation Mode"])
async def resume_exam_simulation(session_id: str = Path(..., description="In-progress exam session ID")):
    """Restores an in-progress simulation exam session with saved answers and remaining time."""
    try:
        data = await simulation_service.get_session_for_resume(session_id)
        return StandardResponse(status=200, message="Exam session restored", data=data)
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))

@app.post("/api/v1/exam/simulation/pause", response_model=StandardResponse[Dict[str, Any]], tags=["Exam Simulation Mode"])
async def pause_exam_simulation(request: ExamPauseRequest):
    """Persists remaining timer and current question index when pausing/leaving an active exam."""
    try:
        res = await simulation_service.pause_session(request.session_id, request.remaining_seconds, request.current_index or 0)
        return StandardResponse(status=200, message="Exam progress saved", data=res)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  DRILL / PRACTICE MODE APIS (Immediate Per-Question Feedback)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@app.post("/api/v1/exam/practice/start", response_model=StandardResponse[PracticeSessionStartResponse], tags=["Practice / Drill Mode"])
async def start_practice_drill(request: PracticeStartRequest):
    """
    Starts a focused drill session for a specific subject/topic.
    Returns the session ID and the first practice question.
    """
    try:
        session_data = await practice_service.start_practice(request)
        return StandardResponse(status=200, message="Practice session started", data=session_data)
    except Exception as e:
        logger.error(f"Failed to start practice drill: {e}\n{traceback.format_exc()}")
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/v1/exam/practice/submit-answer", response_model=StandardResponse[PracticeAnswerResponse], tags=["Practice / Drill Mode"])
async def submit_practice_answer(request: PracticeAnswerRequest):
    """
    Evaluates a single practice question with ZERO LLM latency (< 10ms).
    Instantly returns right/wrong status, correct option, pre-generated explanation, and running streak/score.
    """
    try:
        ans_data = await practice_service.submit_answer(request)
        return StandardResponse(status=200, message="Answer evaluated", data=ans_data)
    except Exception as e:
        logger.error(f"Practice answer evaluation error: {e}\n{traceback.format_exc()}")
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/v1/exam/practice/end", response_model=StandardResponse[PracticeEndResponse], tags=["Practice / Drill Mode"])
async def end_practice_drill(session_id: str = Body(..., embed=True)):
    """Concludes a drill session and returns final performance summary."""
    try:
        summary = await practice_service.end_practice(session_id)
        return StandardResponse(status=200, message="Practice session concluded", data=summary)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/v1/exam/practice/{session_id}/resume", response_model=StandardResponse[Dict[str, Any]], tags=["Practice / Drill Mode"])
async def resume_practice_drill(session_id: str = Path(..., description="In-progress practice session ID")):
    """Restores an in-progress practice drill session from the database."""
    try:
        data = await practice_service.get_session_for_resume(session_id)
        return StandardResponse(status=200, message="Practice session restored", data=data)
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  100% FULLY DYNAMIC CUSTOM EXAM / TEST BUILDER API
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@app.post("/api/v1/exam/custom/start", response_model=StandardResponse[Dict[str, Any]], tags=["Custom Exam Builder"])
async def start_custom_exam(request: CustomExamStartRequest):
    """
    Creates and launches a 100% user-defined custom test or drill.
    Dynamically registers a transient blueprint in memory and launches either Practice or Simulation mode.
    """
    try:
        custom_slug = f"custom_{uuid.uuid4().hex[:8]}"
        topics_list = request.topics or []
        if request.topics_text and not topics_list:
            topics_list = [t.strip() for t in request.topics_text.replace("\n", ",").split(",") if t.strip()]
        if not topics_list:
            topics_list = [request.subject]

        # 1. Create dynamic in-memory blueprint
        blueprint_service.create_dynamic_custom_blueprint(
            exam_id=custom_slug,
            title=request.exam_title,
            subject_name=request.subject,
            topics=topics_list,
            question_count=request.question_count,
            marks_per_q=request.marks_per_question,
            negative_marks=request.negative_marking,
            duration_minutes=request.duration_minutes or max(15, request.question_count * 1),
            languages=[request.language]
        )

        # 2. Launch appropriate engine
        if request.delivery_mode == "practice":
            prac_req = PracticeStartRequest(
                user_id=request.user_id,
                exam_id=custom_slug,
                subject=request.subject,
                topic=topics_list[0] if len(topics_list) == 1 else None,
                difficulty=request.difficulty,
                language=request.language,
                question_count=request.question_count,
                custom_topics=topics_list,
                custom_topics_text=request.topics_text,
                grounding_notes=request.grounding_notes,
            )
            session_data = await practice_service.start_practice(prac_req)
            return StandardResponse(
                status=200, 
                message="Custom practice session started", 
                data={"delivery_mode": "practice", "session": session_data.model_dump(), "exam_id": custom_slug}
            )
        else:
            sim_req = ExamStartRequest(
                user_id=request.user_id,
                exam_id=custom_slug,
                language=request.language,
                difficulty=request.difficulty,
                custom_question_count=request.question_count,
                custom_topics=topics_list,
                custom_topics_text=request.topics_text,
                grounding_notes=request.grounding_notes,
            )
            session_data = await simulation_service.start_exam(sim_req)
            return StandardResponse(
                status=200, 
                message="Custom exam simulation started", 
                data={"delivery_mode": "simulation", "session": session_data.model_dump(), "exam_id": custom_slug}
            )

    except Exception as e:
        logger.error(f"Failed to start custom exam: {e}\n{traceback.format_exc()}")
        raise HTTPException(status_code=400, detail=str(e))

def extract_user_id_from_request(
    request: Request,
    fallback_user_id: Optional[str] = None,
    require_auth: bool = False
) -> str:
    """
    Extracts authenticated user_id from Authorization Bearer JWT token,
    or falls back to explicit user_id param if provided.
    Raises 401 HTTPException if require_auth is True and no identity is found.
    """
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        token = auth_header.split(" ")[1]
        payload = verify_jwt_token(token)
        if payload and "user_id" in payload:
            return payload["user_id"]

    if fallback_user_id and fallback_user_id.strip():
        return fallback_user_id.strip()

    if require_auth:
        raise HTTPException(
            status_code=401,
            detail="Unauthorized: Valid Authorization Bearer token or user_id required."
        )
    return "guest_user"

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  CANDIDATE AUTHENTICATION & PROFILE APIS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@app.get("/api/v1/auth/config", response_model=StandardResponse[Dict[str, Any]], tags=["Candidate Authentication"])
async def get_auth_public_config():
    """Returns non-sensitive public configuration for frontend authentication initialization."""
    from constants import GOOGLE_CLIENT_ID
    return StandardResponse(
        status=200,
        message="Public auth configuration loaded",
        data={
            "google_client_id": GOOGLE_CLIENT_ID or "",
            "auth_providers": ["local", "google"] if GOOGLE_CLIENT_ID else ["local"],
            "app_name": "SarkariAI",
            "version": "1.0.0"
        }
    )

@app.post("/api/v1/auth/register", response_model=StandardResponse[UserAuthResponse], tags=["Candidate Authentication"])
async def register_candidate(request: UserRegisterRequest):
    """Registers a new candidate account with secure PBKDF2 hashing and returns JWT token."""
    try:
        auth_data = await user_service.register_user(request)
        return StandardResponse(status=200, message="Registration successful", data=auth_data)
    except Exception as e:
        logger.error(f"Registration error: {e}")
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/v1/auth/login", response_model=StandardResponse[UserAuthResponse], tags=["Candidate Authentication"])
async def login_candidate(request: UserLoginRequest):
    """Authenticates candidate credentials and returns JWT token."""
    try:
        auth_data = await user_service.login_user(request)
        return StandardResponse(status=200, message="Login successful", data=auth_data)
    except Exception as e:
        logger.error(f"Login error: {e}")
        raise HTTPException(status_code=401, detail=str(e))

@app.post("/api/v1/auth/google", response_model=StandardResponse[UserAuthResponse], tags=["Candidate Authentication"])
async def google_login_candidate(request: GoogleAuthRequest):
    """Authenticates or auto-registers a candidate via Google OAuth/Identity."""
    try:
        auth_data = await user_service.google_authenticate(request)
        return StandardResponse(status=200, message="Google authentication successful", data=auth_data)
    except Exception as e:
        logger.error(f"Google auth error: {e}")
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/v1/auth/forgot-password", response_model=StandardResponse[Dict[str, Any]], tags=["Candidate Authentication"])
async def forgot_candidate_password(request: ForgotPasswordRequest):
    """Generates a 6-digit password reset OTP (valid for 15 minutes)."""
    try:
        res = await user_service.request_password_reset(request.email)
        return StandardResponse(status=200, message="Password reset OTP generated", data=res)
    except Exception as e:
        logger.error(f"Forgot password error: {e}")
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/v1/auth/reset-password", response_model=StandardResponse[Dict[str, Any]], tags=["Candidate Authentication"])
async def reset_candidate_password(request: ResetPasswordRequest):
    """Verifies OTP and sets new password for candidate account."""
    try:
        res = await user_service.reset_password(request)
        return StandardResponse(status=200, message="Password reset successfully", data=res)
    except Exception as e:
        logger.error(f"Reset password error: {e}")
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/v1/auth/me", response_model=StandardResponse[UserProfile], tags=["Candidate Authentication"])
async def get_current_candidate(request: Request):
    """Fetches profile of currently authenticated candidate via JWT Bearer token."""
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid Authorization header.")
    token = auth_header.split(" ")[1]
    payload = verify_jwt_token(token)
    if not payload or "user_id" not in payload:
        raise HTTPException(status_code=401, detail="Session expired or invalid token.")

    profile = await user_service.get_user_profile(payload["user_id"])
    if not profile:
        raise HTTPException(status_code=404, detail="Candidate not found.")
    return StandardResponse(status=200, message="Profile retrieved", data=profile)

@app.put("/api/v1/user/profile", response_model=StandardResponse[UserProfile], tags=["Candidate Authentication"])
async def update_candidate_profile(request: Request, body: UserProfileUpdateRequest):
    """Updates profile information and/or password for authenticated candidate."""
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid Authorization header.")
    token = auth_header.split(" ")[1]
    payload = verify_jwt_token(token)
    if not payload or "user_id" not in payload:
        raise HTTPException(status_code=401, detail="Session expired or invalid token.")

    try:
        updated = await user_service.update_user_profile(payload["user_id"], body)
        return StandardResponse(status=200, message="Profile updated successfully", data=updated)
    except Exception as e:
        logger.error(f"Profile update error: {e}")
        raise HTTPException(status_code=400, detail=str(e))

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  CANDIDATE DASHBOARD, ANALYTICS & REVIEW APIS
#ok
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━



@app.get("/api/v1/user/dashboard", response_model=StandardResponse[UserDashboardResponse], tags=["Candidate Analytics"])
async def get_candidate_dashboard(request: Request, user_id: Optional[str] = Query(None)):
    """
    Returns aggregated metrics, subject mastery breakdowns, streaks, and AI study recommendations.
    """
    uid = extract_user_id_from_request(request, user_id)
    dash = await user_service.get_user_dashboard(uid)
    return StandardResponse(status=200, message="Dashboard metrics computed", data=dash)

@app.get("/api/v1/user/history", response_model=StandardResponse[List[RecentSessionSummary]], tags=["Candidate Analytics"])
async def get_candidate_history(request: Request, user_id: Optional[str] = Query(None)):
    """Returns chronological list of all tests taken by candidate."""
    uid = extract_user_id_from_request(request, user_id)
    history = await user_service.get_user_history(uid)
    return StandardResponse(status=200, message="History retrieved", data=history)

@app.get("/api/v1/user/review/{session_id}", response_model=StandardResponse[SessionReviewResponse], tags=["Candidate Analytics"])
async def get_test_review(session_id: str = Path(..., description="Target exam or practice session ID")):
    """
    Returns full question-by-question comparative review of a completed test (selected vs correct answers + explanations).
    """
    review = await user_service.get_session_review(session_id)
    if not review:
        raise HTTPException(status_code=404, detail="Session review not found or session incomplete.")
    return StandardResponse(status=200, message="Session review loaded", data=review)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  FEATURE: SARKARI SAFAR RANK CLIMB GAMIFICATION APIS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@app.post("/api/v1/rank-climb/start", response_model=StandardResponse[RankClimbStartResponse], tags=["Sarkari Safar: Rank Climb"])
async def start_rank_climb_round(request: Request, body: RankClimbStartRequest):
    """
    Initializes a new 10-question Sarkari Safar Rank Climb speed test round.
    Answers are graded under a 15-second timer with speed and streak multipliers.
    """
    uid = extract_user_id_from_request(request)
    try:
        data = await rank_climb_service.start_session(uid, body)
        return StandardResponse(status=200, message="Rank climb round started", data=data)
    except Exception as e:
        logger.error(f"[RankClimb] Failed to start round: {e}\n{traceback.format_exc()}")
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/v1/rank-climb/answer", response_model=StandardResponse[RankClimbAnswerResponse], tags=["Sarkari Safar: Rank Climb"])
async def submit_rank_climb_answer(request: Request, body: RankClimbAnswerRequest):
    """
    Evaluates candidate's answer with sub-10ms latency, calculates speed/streak XP bonuses,
    and updates candidate's total XP standing and Sarkari rank tier.
    """
    uid = extract_user_id_from_request(request)
    try:
        data = await rank_climb_service.submit_answer(uid, body)
        return StandardResponse(status=200, message="Answer evaluated", data=data)
    except Exception as e:
        logger.error(f"[RankClimb] Failed to evaluate answer: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/v1/rank-climb/summary/{session_id}", response_model=StandardResponse[RankClimbEndResponse], tags=["Sarkari Safar: Rank Climb"])
async def get_rank_climb_summary(request: Request, session_id: str = Path(..., description="Completed round session ID")):
    """
    Returns end-of-round performance summary, accuracy, best streak, and new Sarkari rank standing.
    """
    uid = extract_user_id_from_request(request)
    try:
        data = await rank_climb_service.get_session_summary(uid, session_id)
        return StandardResponse(status=200, message="Round summary retrieved", data=data)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/v1/rank-climb/profile", response_model=StandardResponse[UserXPProfile], tags=["Sarkari Safar: Rank Climb"])
async def get_rank_climb_profile(request: Request, user_id: Optional[str] = Query(None)):
    """
    Returns candidate's current XP, Sarkari rank name, badge, and progress toward next rank tier.
    """
    uid = extract_user_id_from_request(request, user_id)
    try:
        data = await rank_climb_service.get_user_xp_profile(uid)
        return StandardResponse(status=200, message="XP Profile loaded", data=data)
    except Exception as e:
        logger.error(f"[RankClimb] Failed to load XP profile for {uid}: {e}\n{traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=f"Failed to load Rank Climb profile: {e}")


@app.get("/api/v1/rank-climb/leaderboard", response_model=StandardResponse[RankClimbLeaderboardResponse], tags=["Sarkari Safar: Rank Climb"])
async def get_rank_climb_leaderboard(request: Request, limit: int = Query(25, ge=5, le=100)):
    """
    Returns the Sarkari Safar global leaderboard ranking candidates by total XP and highest streaks.
    """
    auth_header = request.headers.get("Authorization")
    uid = None
    if auth_header and auth_header.startswith("Bearer "):
        payload = verify_jwt_token(auth_header.split(" ")[1])
        if payload:
            uid = payload.get("user_id")

    data = await rank_climb_service.get_leaderboard(user_id=uid, limit=limit)
    return StandardResponse(status=200, message="Leaderboard loaded", data=data)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  FEATURE F13: ADMIN DASHBOARD & SYSTEM MONITORING APIS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@app.get("/api/v1/admin/dashboard", response_model=StandardResponse[AdminDashboardResponse], tags=["Admin Dashboard & System Monitoring"])
async def get_admin_dashboard_overview(request: Request):
    """
    Returns consolidated high-level system KPIs, target exam distribution,
    top attempted exams, 7-day token trends, live candidate activity feed, and SQLite database health.
    """
    verify_admin_access(request)
    try:
        data = await admin_service.get_dashboard_overview()
        return StandardResponse(status=200, message="Admin dashboard metrics computed successfully", data=data)
    except Exception as e:
        logger.error(f"[Admin] Dashboard overview computation error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Admin dashboard computation error: {str(e)}")


@app.get("/api/v1/admin/analytics/exams", response_model=StandardResponse[List[ExamPopularityStats]], tags=["Admin Dashboard & System Monitoring"])
async def get_admin_exam_popularity(request: Request):
    """
    Returns detailed popularity, average score, average accuracy, and completion rate breakdown per exam blueprint.
    """
    verify_admin_access(request)
    try:
        stats = await admin_service.get_exam_popularity_analytics()
        return StandardResponse(status=200, message="Exam popularity statistics retrieved", data=stats)
    except Exception as e:
        logger.error(f"[Admin] Exam popularity analytics error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Exam analytics error: {str(e)}")


@app.get("/api/v1/admin/analytics/tokens", response_model=StandardResponse[AdminTokenCostAnalytics], tags=["Admin Dashboard & System Monitoring"])
async def get_admin_token_analytics(request: Request, days: int = Query(30, ge=1, le=90, description="Time series window in days")):
    """
    Returns granular daily LLM token consumption, estimated USD/INR expenditure, and LangGraph agent node-level breakdowns.
    """
    verify_admin_access(request)
    try:
        analytics = await admin_service.get_token_cost_analytics(days=days)
        return StandardResponse(status=200, message=f"Token cost analytics retrieved for last {days} days", data=analytics)
    except Exception as e:
        logger.error(f"[Admin] Token analytics error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Token analytics error: {str(e)}")


@app.get("/api/v1/admin/candidates", response_model=StandardResponse[PaginatedCandidatesResponse], tags=["Admin Dashboard & System Monitoring"])
async def get_admin_candidates_list(
    request: Request,
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    search: Optional[str] = Query(None, description="Search filter by candidate name or email")
):
    """
    Returns paginated directory of registered candidates with total tests attempted, questions solved, and overall accuracy.
    """
    verify_admin_access(request)
    try:
        candidates = await admin_service.get_candidates_list(page=page, limit=limit, search=search)
        return StandardResponse(status=200, message="Candidates list retrieved", data=candidates)
    except Exception as e:
        logger.error(f"[Admin] Candidates list query error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Candidates query error: {str(e)}")


@app.get("/api/v1/admin/sessions/live", response_model=StandardResponse[List[AdminLiveSessionFeed]], tags=["Admin Dashboard & System Monitoring"])
async def get_admin_live_sessions_feed(request: Request, limit: int = Query(25, ge=1, le=100, description="Maximum feed events")):
    """
    Returns real-time unified stream of recent test simulations and practice drills across all candidates.
    """
    verify_admin_access(request)
    try:
        feed = await admin_service.get_recent_activity_feed(limit=limit)
        return StandardResponse(status=200, message="Live test activity feed retrieved", data=feed)
    except Exception as e:
        logger.error(f"[Admin] Live sessions feed error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Live feed error: {str(e)}")


@app.get("/api/v1/admin/candidate/{user_id}", response_model=StandardResponse[AdminCandidateDetailResponse], tags=["Admin Dashboard & System Monitoring"])
async def get_admin_candidate_detail(request: Request, user_id: str):
    """
    Returns complete 360-degree profile, gamification XP status, performance metrics, and test history for a candidate.
    """
    verify_admin_access(request)
    try:
        data = await admin_service.get_candidate_deep_dive(user_id=user_id)
        return StandardResponse(status=200, message="Candidate profile retrieved", data=data)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"[Admin] Candidate deep dive error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Candidate deep dive error: {str(e)}")


@app.get("/api/v1/admin/sessions/{session_id}/inspect", response_model=StandardResponse[AdminSessionInspectionResponse], tags=["Admin Dashboard & System Monitoring"])
async def get_admin_session_inspection(request: Request, session_id: str):
    """
    Returns full question-by-question audit of any simulation, practice, or rank climb test attempt.
    """
    verify_admin_access(request)
    try:
        data = await admin_service.get_session_inspection(session_id=session_id)
        return StandardResponse(status=200, message="Session audit loaded", data=data)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"[Admin] Session inspection error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Session inspection error: {str(e)}")


@app.post("/api/v1/admin/candidate/{user_id}/reset-password", response_model=StandardResponse[Dict[str, Any]], tags=["Admin Dashboard & System Monitoring"])
async def admin_reset_candidate_password(request: Request, user_id: str, body: AdminResetPasswordRequest):
    """
    Overrides candidate password with administrative authorization.
    """
    verify_admin_access(request)
    try:
        data = await admin_service.admin_reset_user_password(user_id=user_id, new_password=body.new_password)
        return StandardResponse(status=200, message="Password updated successfully", data=data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"[Admin] Password reset error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/api/v1/admin/candidate/{user_id}/target-exam", response_model=StandardResponse[Dict[str, Any]], tags=["Admin Dashboard & System Monitoring"])
async def admin_update_candidate_target_exam(request: Request, user_id: str, body: AdminUpdateTargetExamRequest):
    """
    Reassigns candidate primary target examination track.
    """
    verify_admin_access(request)
    try:
        data = await admin_service.admin_update_target_exam(user_id=user_id, target_exam=body.target_exam)
        return StandardResponse(status=200, message="Target exam updated successfully", data=data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"[Admin] Target exam update error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/v1/admin/sessions/{session_id}", response_model=StandardResponse[Dict[str, Any]], tags=["Admin Dashboard & System Monitoring"])
async def admin_delete_test_session(request: Request, session_id: str):
    """
    Deletes a test attempt from database records.
    """
    verify_admin_access(request)
    try:
        data = await admin_service.admin_delete_session(session_id=session_id)
        return StandardResponse(status=200, message="Session deleted", data=data)
    except Exception as e:
        logger.error(f"[Admin] Session deletion error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


from fastapi.responses import PlainTextResponse

@app.get("/api/v1/admin/candidates/export.csv", response_class=PlainTextResponse, tags=["Admin Dashboard & System Monitoring"])
async def export_candidates_directory_csv(request: Request):
    """
    Generates and downloads full candidate directory as standard CSV file.
    """
    verify_admin_access(request)
    try:
        csv_content = await admin_service.export_candidates_csv()
        return PlainTextResponse(
            content=csv_content,
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=candidates_directory_export.csv"}
        )
    except Exception as e:
        logger.error(f"[Admin] CSV export error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"CSV export error: {str(e)}")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  SERVE PROJECT LOGO
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
from fastapi.responses import FileResponse

_PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))

@app.get("/logo.svg", include_in_schema=False)
async def serve_logo():
    """Serve the SarkariAI project logo SVG."""
    logo_path = os.path.join(_PROJECT_ROOT, "logo.svg")
    if not os.path.exists(logo_path):
        logo_path = os.path.join(_PROJECT_ROOT, "frontend", "logo.svg")
    if os.path.exists(logo_path):
        return FileResponse(logo_path, media_type="image/svg+xml")
    raise HTTPException(status_code=404, detail="Logo not found")


@app.get("/favicon.ico", include_in_schema=False)
async def serve_favicon():
    """Serve the SarkariAI tab favicon."""
    logo_path = os.path.join(_PROJECT_ROOT, "logo.svg")
    if not os.path.exists(logo_path):
        logo_path = os.path.join(_PROJECT_ROOT, "frontend", "logo.svg")
    if os.path.exists(logo_path):
        return FileResponse(logo_path, media_type="image/svg+xml")
    raise HTTPException(status_code=404, detail="Favicon not found")


@app.get("/sitemap.xml", include_in_schema=False)
async def serve_sitemap():
    """Serve the SEO sitemap for Google Search Console."""
    sitemap_path = os.path.join(_PROJECT_ROOT, "frontend", "sitemap.xml")
    if not os.path.exists(sitemap_path):
        sitemap_path = os.path.join(_PROJECT_ROOT, "sitemap.xml")
    if os.path.exists(sitemap_path):
        return FileResponse(sitemap_path, media_type="application/xml; charset=utf-8")
    raise HTTPException(status_code=404, detail="Sitemap not found")


@app.get("/robots.txt", include_in_schema=False)
async def serve_robots():
    """Serve robots.txt for search engine crawlers."""
    robots_path = os.path.join(_PROJECT_ROOT, "frontend", "robots.txt")
    if not os.path.exists(robots_path):
        robots_path = os.path.join(_PROJECT_ROOT, "robots.txt")
    if os.path.exists(robots_path):
        return FileResponse(robots_path, media_type="text/plain; charset=utf-8")
    raise HTTPException(status_code=404, detail="robots.txt not found")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  STATIC FRONTEND & ASSET MOUNT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
import mimetypes
from fastapi.staticfiles import StaticFiles

mimetypes.init()
mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("text/css", ".css")
mimetypes.add_type("image/svg+xml", ".svg")
mimetypes.add_type("text/html", ".html")

frontend_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "frontend")

if os.path.exists(frontend_dir):
    # Mount asset directories
    css_dir = os.path.join(frontend_dir, "css")
    js_dir = os.path.join(frontend_dir, "js")
    if os.path.exists(css_dir):
        app.mount("/css", StaticFiles(directory=css_dir), name="css")
    if os.path.exists(js_dir):
        app.mount("/js", StaticFiles(directory=js_dir), name="js")

    # Explicit Root Route
    @app.get("/", include_in_schema=False)
    async def serve_root():
        index_path = os.path.join(frontend_dir, "index.html")
        if os.path.exists(index_path):
            return FileResponse(
                index_path,
                media_type="text/html",
                headers={"Cache-Control": "no-cache, no-store, must-revalidate", "Pragma": "no-cache", "Expires": "0"},
            )
        raise HTTPException(status_code=404, detail="Frontend index.html not found")

    @app.middleware("http")
    async def add_static_no_cache_headers(request: Request, call_next):
        response = await call_next(request)
        path = request.url.path
        if path == "/" or path.endswith((".html", ".js", ".css")):
            response.headers["Cache-Control"] = "no-cache, must-revalidate"
        return response

    # Fallback mount for other root assets (e.g. logo.svg)
    app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")





