# model/question_schema.py
# Pydantic schemas for MCQs, Chunks, Exam Simulation, and Practice Drill modes.

from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  CORE MCQ MODELS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class MCQOption(BaseModel):
    """An individual option in an MCQ question."""
    id: str = Field(..., description="Option key: 'A', 'B', 'C', or 'D'")
    text: str = Field(..., description="The option text content")

class MCQQuestion(BaseModel):
    """Full internal representation of a generated MCQ question."""
    id: str = Field(..., description="Unique question ID")
    exam_id: str = Field(..., description="Associated exam ID")
    subject: str = Field(..., description="Subject name")
    topic: str = Field(..., description="Specific syllabus topic")
    difficulty: str = Field("medium", description="Difficulty tier: 'easy', 'medium', 'hard'")
    language: str = Field("gu", description="Language medium: 'gu', 'hi', 'en'")
    marks: float = Field(1.0, description="Marks for correct answer")
    negative_marks: float = Field(0.25, description="Penalty for wrong answer")
    question_text: str = Field(..., description="Question stem text")
    options: List[MCQOption] = Field(..., description="List of 4 choices (A, B, C, D)")
    correct_option_id: str = Field(..., description="Correct option identifier ('A', 'B', 'C', 'D')")
    explanation: str = Field(..., description="Detailed pre-generated solution explanation")
    bloom_taxonomy_level: Optional[str] = Field("comprehension", description="Recall, Application, Analysis")

class PublicQuestion(BaseModel):
    """Safe question view for candidates during test attempt (no answers or explanations)."""
    id: str
    exam_id: str
    subject: str
    topic: str
    difficulty: str
    language: str
    marks: float
    negative_marks: float
    question_text: str
    options: List[MCQOption]

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  CHUNK GENERATION SCHEMAS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class QuestionChunk(BaseModel):
    """A generated chunk of questions from a topic worker."""
    chunk_index: int
    subject: str
    topic: str
    language: str
    questions: List[MCQQuestion]

class GenerateQuestionsRequest(BaseModel):
    """Request payload for chunked question generation."""
    exam_id: str = Field(..., description="Target exam ID (e.g., 'gpsc_class_1_2')")
    mode: Literal["official", "custom"] = Field("official", description="Official blueprint or custom overrides")
    language: str = Field("gu", description="Language medium ('gu', 'hi', 'en')")
    difficulty: str = Field("medium", description="Target difficulty ('easy', 'medium', 'hard')")
    total_questions: Optional[int] = Field(None, description="Override total count for custom mode")
    chunk_size: int = Field(5, description="Number of questions per parallel chunk worker")
    subject_overrides: Optional[Dict[str, int]] = Field(None, description="Optional map of subject -> question count")
    custom_topics: Optional[List[str]] = Field(None, description="Custom candidate focus topics with highest generation priority")
    custom_topics_text: Optional[str] = Field(None, description="Raw user-entered custom topics string")

class GenerateQuestionsResponse(BaseModel):
    """Response payload for non-streaming batch generation."""
    exam_id: str
    language: str
    total_generated: int
    chunks_count: int
    questions: List[MCQQuestion]

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  EXAM SIMULATION MODE (Batch Mode: Full Paper -> Submit -> Report)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class ExamStartRequest(BaseModel):
    """Payload to start a full exam simulation attempt."""
    user_id: str = Field(..., description="Unique candidate ID")
    exam_id: str = Field(..., description="Exam ID (e.g. 'gpsc_class_1_2')")
    language: str = Field("gu", description="Language medium ('gu', 'hi', 'en')")
    difficulty: str = Field("medium", description="Difficulty tier")
    custom_question_count: Optional[int] = Field(None, description="Override question count if testing shorter paper")
    custom_topics: Optional[List[str]] = Field(None, description="Custom focus topics specified by candidate with top priority")
    custom_topics_text: Optional[str] = Field(None, description="Raw text string of custom topics")
    grounding_notes: Optional[str] = Field(None, description="Optional study notes/syllabus to synthesize questions strictly from")

class ExamSessionStartResponse(BaseModel):
    """Returned when an exam session starts."""
    session_id: str
    user_id: str
    exam_id: str
    title: str
    total_questions: int
    total_marks: float
    duration_minutes: int
    time_limit_seconds: int
    negative_marking: float
    started_at: str
    questions: List[PublicQuestion]

class ExamSaveAnswerRequest(BaseModel):
    """Progressive auto-save of a single answer in an exam attempt."""
    session_id: str = Field(..., description="Active exam session ID")
    question_id: str = Field(..., description="Target question ID")
    selected_option_id: Optional[str] = Field(None, description="'A', 'B', 'C', 'D' or null to clear answer")
    time_spent_seconds: Optional[int] = Field(0, description="Time spent on this question")
    is_marked_for_review: Optional[bool] = Field(False, description="Flagged for review")
    remaining_seconds: Optional[int] = Field(None, description="Remaining timer seconds to persist for pause/resume")
    current_index: Optional[int] = Field(None, description="Current question index to persist for resume")

class ExamPauseRequest(BaseModel):
    """Persists remaining timer and current index when pausing/leaving an active exam."""
    session_id: str = Field(..., description="Active exam session ID")
    remaining_seconds: int = Field(..., ge=0, description="Remaining seconds on exam timer")
    current_index: Optional[int] = Field(0, ge=0, description="Current question index")

class ExamSubmitRequest(BaseModel):
    """Final submission payload for the whole exam paper."""
    session_id: str = Field(..., description="Active exam session ID")
    answers: Optional[Dict[str, Optional[str]]] = Field(None, description="Optional map of question_id -> selected_option_id (if not auto-saved)")

class SubjectScoreBreakdown(BaseModel):
    """Subject-wise score analysis in final report card."""
    subject: str
    total_questions: int
    attempted: int
    correct: int
    wrong: int
    unattempted: int
    marks_obtained: float
    total_marks: float
    accuracy_percentage: float

class QuestionEvaluationDetail(BaseModel):
    """Full detail of a graded question in the post-submission report."""
    question_id: str
    subject: str
    topic: str
    question_text: str
    options: List[MCQOption]
    selected_option_id: Optional[str]
    correct_option_id: str
    is_correct: bool
    is_attempted: bool
    marks_awarded: float
    explanation: str

class ExamReportCard(BaseModel):
    """Complete comprehensive report card delivered after full exam submission."""
    session_id: str
    user_id: str
    exam_id: str
    title: str
    status: str
    total_questions: int
    attempted_count: int
    correct_count: int
    wrong_count: int
    unattempted_count: int
    total_marks: float
    marks_obtained: float
    percentage: float
    accuracy_percentage: float
    duration_seconds: int
    negative_marking_rule: float
    subject_breakdown: List[SubjectScoreBreakdown]
    questions_evaluation: List[QuestionEvaluationDetail]

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  DRILL / PRACTICE MODE (Immediate Feedback: Per-Question)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class PracticeStartRequest(BaseModel):
    """Payload to start a focused drill / practice session."""
    user_id: str = Field(..., description="Unique candidate identifier")
    exam_id: str = Field(..., description="Exam context (e.g. 'gpsc_class_1_2')")
    subject: str = Field(..., description="Subject to drill, e.g. 'Gujarat History'")
    topic: Optional[str] = Field(None, description="Specific topic to drill (e.g. 'Solanki Dynasty')")
    difficulty: str = Field("medium", description="Difficulty tier")
    language: str = Field("gu", description="Language medium")
    question_count: int = Field(10, ge=1, le=200, description="Total questions to drill in this session (any number 1-200)")
    custom_topics: Optional[List[str]] = Field(None, description="Specific custom topics candidate wants to drill with top priority")
    custom_topics_text: Optional[str] = Field(None, description="Raw text of candidate custom focus topics")
    grounding_notes: Optional[str] = Field(None, description="Optional study notes/syllabus to synthesize questions strictly from")

class PracticeSessionStartResponse(BaseModel):
    """Returned when a practice drill begins."""
    session_id: str
    user_id: str
    exam_id: str
    subject: str
    topic: Optional[str]
    difficulty: str
    language: str
    total_questions: int
    current_index: int
    first_question: PublicQuestion

class PracticeAnswerRequest(BaseModel):
    """Candidate's answer submission for a single question in practice mode."""
    session_id: str = Field(..., description="Active practice session ID")
    question_id: str = Field(..., description="ID of question being answered")
    selected_option_id: str = Field(..., description="Selected option: 'A', 'B', 'C', or 'D'")
    time_spent_seconds: Optional[int] = Field(None, description="Time spent on this question")

class PracticeAnswerResponse(BaseModel):
    """Instantaneous evaluation & explanation for the answered question."""
    session_id: str
    question_id: str
    is_correct: bool
    selected_option_id: str
    correct_option_id: str
    explanation: str
    running_score: float
    current_streak: int
    total_attempted: int
    correct_count: int
    wrong_count: int
    accuracy_percentage: float
    next_question: Optional[PublicQuestion] = Field(None, description="Next question in drill queue or null if finished")
    is_session_completed: bool

class PracticeEndResponse(BaseModel):
    """Summary of a completed practice drill session."""
    session_id: str
    user_id: str
    exam_id: str
    subject: str
    topic: Optional[str]
    total_questions: int
    attempted_count: int
    correct_count: int
    wrong_count: int
    accuracy_percentage: float
    final_score: float
    max_streak: int

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  100% DYNAMIC CUSTOM EXAM / TEST BUILDER SCHEMAS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class CustomExamStartRequest(BaseModel):
    """Payload to create and launch a 100% user-defined custom exam or drill."""
    user_id: str = Field(..., description="Unique candidate ID")
    exam_title: str = Field(..., description="Custom Exam Title (e.g. 'AIIMS Trauma Nursing Special')")
    subject: str = Field(..., description="Subject domain name (e.g. 'Critical Care & Emergency')")
    topics: Optional[List[str]] = Field(None, description="List of specific sub-topics/scenarios")
    topics_text: Optional[str] = Field(None, description="Raw comma/line separated string of topics")
    question_count: int = Field(10, ge=1, le=200, description="Total questions to generate (any number 1-200)")
    marks_per_question: float = Field(1.0, description="Marks awarded for correct answer")
    negative_marking: float = Field(0.25, description="Penalty deducted per wrong answer")
    duration_minutes: Optional[int] = Field(None, description="Time limit in minutes (for simulation mode)")
    language: str = Field("gu", description="Language medium: 'gu', 'en', 'hi'")
    difficulty: str = Field("medium", description="Difficulty tier: 'easy', 'medium', 'hard'")
    grounding_notes: Optional[str] = Field(None, description="Custom study notes / reference material for the AI to synthesize questions from")
    delivery_mode: Literal["practice", "simulation"] = Field("practice", description="'practice' (instant feedback) or 'simulation' (timed paper)")
