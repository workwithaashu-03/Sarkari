# model/admin_schema.py
# Pydantic Schemas for Feature F13: Admin Dashboard & System Health Monitoring.

from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class AdminOverviewKPIs(BaseModel):
    """High-level system metrics & activity KPIs."""
    total_registered_candidates: int = Field(0, description="Total registered candidate accounts")
    new_candidates_today: int = Field(0, description="New candidates registered since 00:00 IST today")
    new_candidates_this_week: int = Field(0, description="New candidates registered in the last 7 days")
    total_test_sessions: int = Field(0, description="Total simulation and practice sessions across all time")
    total_simulations: int = Field(0, description="Total exam simulation attempts")
    total_practice_drills: int = Field(0, description="Total practice drill sessions")
    active_sessions_today: int = Field(0, description="Test sessions initiated or updated today")
    completed_sessions_today: int = Field(0, description="Test sessions submitted today")
    completion_rate_percentage: float = Field(0.0, description="Percentage of started simulations submitted")
    total_questions_in_bank: int = Field(0, description="Total unique MCQs generated and saved in database")
    total_tokens_consumed: int = Field(0, description="Grand total LLM tokens consumed across all sessions")
    estimated_total_cost_usd: float = Field(0.0, description="Estimated total LLM cost in USD")
    estimated_total_cost_inr: float = Field(0.0, description="Estimated total LLM cost in INR (@ 85 INR/USD)")


class ExamPopularityStats(BaseModel):
    """Exam-wise breakdown of attempts, average performance, and completion rates."""
    exam_id: str
    title: str
    total_attempts: int
    simulation_attempts: int
    practice_attempts: int
    completed_attempts: int
    completion_rate: float
    average_score: float
    average_accuracy: float


class DailyTokenUsage(BaseModel):
    """Time-series daily LLM token consumption and estimated cost."""
    date: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    call_count: int
    estimated_cost_usd: float
    estimated_cost_inr: float


class NodeTokenUsage(BaseModel):
    """Token consumption grouped by LangGraph agent node."""
    node_name: str
    model_name: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    call_count: int
    percentage_of_total: float


class AdminTokenCostAnalytics(BaseModel):
    """Detailed LLM token consumption & pricing breakdown."""
    grand_total_tokens: int
    total_prompt_tokens: int
    total_completion_tokens: int
    total_call_count: int
    estimated_cost_usd: float
    estimated_cost_inr: float
    daily_trend: List[DailyTokenUsage]
    node_breakdown: List[NodeTokenUsage]


class AdminCandidateSummary(BaseModel):
    """Summary of a candidate account for admin management."""
    user_id: str
    name: str
    email: str
    target_exam: Optional[str]
    preferred_language: str
    auth_provider: str
    total_tests_taken: int
    total_questions_solved: int
    overall_accuracy_percentage: float
    created_at: str
    last_active_at: Optional[str]


class PaginatedCandidatesResponse(BaseModel):
    """Paginated list of registered candidates."""
    total_count: int
    page: int
    limit: int
    total_pages: int
    candidates: List[AdminCandidateSummary]


class AdminLiveSessionFeed(BaseModel):
    """Live activity event of a candidate test attempt."""
    session_id: str
    user_id: str
    user_name: str
    user_email: str
    exam_id: str
    exam_title: str
    mode: str
    status: str
    score: float
    total_marks: float
    accuracy_percentage: float
    started_at: str
    submitted_at: Optional[str]


class TargetExamDistribution(BaseModel):
    """Candidate distribution by target examination."""
    target_exam: str
    exam_title: str
    candidate_count: int
    percentage: float


class AdminDashboardResponse(BaseModel):
    """Consolidated main Admin Dashboard payload."""
    kpis: AdminOverviewKPIs
    target_exam_distribution: List[TargetExamDistribution]
    top_attempted_exams: List[ExamPopularityStats]
    recent_7_days_tokens: List[DailyTokenUsage]
    live_activity_feed: List[AdminLiveSessionFeed]
    database_status: Dict[str, Any]


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  FEATURE F14: CANDIDATE 360 & SESSION INSPECTION SCHEMAS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class AdminSessionDetail(BaseModel):
    """Granular record of an individual test attempt."""
    session_id: str
    exam_id: str
    exam_title: str
    mode: str                            # 'simulation' | 'practice' | 'rank_climb'
    subject: Optional[str] = None
    topic: Optional[str] = None
    difficulty: Optional[str] = None
    language: str = "gu"
    status: str
    score: float = 0.0
    total_marks: float = 0.0
    accuracy_percentage: float = 0.0
    correct_count: int = 0
    wrong_count: int = 0
    unattempted_count: int = 0
    duration_seconds: Optional[int] = 0
    started_at: str
    completed_at: Optional[str] = None


class AdminSubjectPerformance(BaseModel):
    """Subject/domain breakdown of candidate mastery."""
    subject: str
    attempted: int = 0
    correct: int = 0
    wrong: int = 0
    accuracy_percentage: float = 0.0


class AdminCandidateDetailResponse(BaseModel):
    """Comprehensive 360-degree candidate profile and test activity dossier."""
    user_id: str
    name: str
    email: str
    target_exam: Optional[str] = None
    target_exam_title: Optional[str] = None
    preferred_language: str = "gu"
    auth_provider: str = "local"
    created_at: str
    last_active_at: Optional[str] = None
    # Gamification & XP
    total_xp: int = 0
    rank_index: int = 0
    rank_title: str = "Aspirant"
    all_time_best_streak: int = 0
    # Overall Performance KPIs
    total_simulations: int = 0
    total_practice_drills: int = 0
    total_tests_taken: int = 0
    total_questions_solved: int = 0
    total_correct: int = 0
    total_wrong: int = 0
    overall_accuracy_percentage: float = 0.0
    total_time_spent_seconds: int = 0
    average_score: float = 0.0
    best_score: float = 0.0
    # Subject-wise mastery & detailed sessions
    subject_mastery: List[AdminSubjectPerformance] = []
    sessions: List[AdminSessionDetail] = []


class AdminSessionQuestionItem(BaseModel):
    """Individual question review item for administrative audit."""
    question_id: str
    index: int
    subject: str
    topic: str
    difficulty: str
    question_text: str
    options: List[Dict[str, Any]]
    correct_option_id: str
    selected_option_id: Optional[str] = None
    is_correct: Optional[bool] = None
    is_attempted: bool = False
    explanation: str = ""
    time_spent_seconds: Optional[int] = 0


class AdminSessionInspectionResponse(BaseModel):
    """Full question-by-question administrative audit of a candidate test session."""
    session_id: str
    user_id: str
    user_name: str
    user_email: str
    exam_id: str
    exam_title: str
    mode: str
    status: str
    total_questions: int
    total_marks: float
    score: float
    accuracy_percentage: float
    correct_count: int
    wrong_count: int
    unattempted_count: int
    started_at: str
    completed_at: Optional[str] = None
    duration_seconds: Optional[int] = 0
    questions: List[AdminSessionQuestionItem] = []


class AdminResetPasswordRequest(BaseModel):
    """Admin password override request."""
    new_password: str = Field(..., min_length=6, description="New plaintext password for candidate")


class AdminUpdateTargetExamRequest(BaseModel):
    """Admin candidate exam track reassignment."""
    target_exam: str = Field(..., description="Valid blueprint exam ID")
