# model/user_schema.py
# Pydantic schemas for User Management, Candidate Authentication, Performance Dashboard & Review.

from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

class UserRegisterRequest(BaseModel):
    """Payload to register a new candidate account."""
    name: str = Field(..., min_length=2, description="Candidate full name")
    email: str = Field(..., description="Valid email address")
    password: str = Field(..., min_length=6, description="Password (min 6 characters)")
    target_exam: Optional[str] = Field(None, description="Target exam slug (e.g., 'gsssb_staff_nurse')")
    preferred_language: str = Field("gu", description="Default medium ('gu', 'en', 'hi')")

class UserLoginRequest(BaseModel):
    """Payload for candidate authentication."""
    email: str = Field(..., description="Registered email address")
    password: str = Field(..., description="Account password")

class GoogleAuthRequest(BaseModel):
    """Payload for Google Sign-In authentication."""
    token: Optional[str] = Field(None, description="Google OAuth/ID token")
    email: Optional[str] = Field(None, description="Google account email (optional if token provided)")
    name: Optional[str] = Field(None, description="Google account display name (optional if token provided)")
    google_id: Optional[str] = Field(None, description="Google user identifier")
    target_exam: Optional[str] = Field("gsssb_staff_nurse", description="Target exam track")
    preferred_language: Optional[str] = Field("gu", description="Preferred language")

class ForgotPasswordRequest(BaseModel):
    """Payload to initiate password reset via OTP."""
    email: str = Field(..., description="Registered candidate email address")

class ResetPasswordRequest(BaseModel):
    """Payload to verify OTP and set a new password."""
    email: str = Field(..., description="Registered candidate email address")
    otp_code: str = Field(..., min_length=4, max_length=8, description="6-digit reset OTP")
    new_password: str = Field(..., min_length=6, description="New strong password")

class UserProfile(BaseModel):
    """Public candidate profile data."""
    user_id: str
    name: str
    email: str
    target_exam: Optional[str] = None
    preferred_language: str = "gu"
    created_at: str

class UserProfileUpdateRequest(BaseModel):
    """Payload to update candidate personal details and password."""
    name: Optional[str] = Field(None, min_length=2, description="Updated candidate name")
    target_exam: Optional[str] = Field(None, description="Updated target examination track")
    preferred_language: Optional[str] = Field(None, description="Updated preferred language ('gu', 'en', 'hi')")
    current_password: Optional[str] = Field(None, description="Required only if changing password")
    new_password: Optional[str] = Field(None, min_length=6, description="New password")

class UserAuthResponse(BaseModel):
    """Returned upon successful registration or login."""
    token: str
    user: UserProfile

class SubjectMastery(BaseModel):
    """Per-subject accuracy breakdown."""
    subject: str
    total_attempted: int
    correct_count: int
    accuracy_percentage: float
    status: str  # "Mastered" | "Proficient" | "Needs Practice" | "Needs Revision"

class RecentSessionSummary(BaseModel):
    """Summary of a past test session."""
    session_id: str
    exam_id: str
    exam_title: str
    mode: str  # 'simulation' | 'practice'
    subject: Optional[str] = None
    score: float
    total_marks: float
    accuracy_percentage: float
    status: str
    timestamp: str

class UserDashboardResponse(BaseModel):
    """Aggregated performance metrics for candidate dashboard."""
    user: UserProfile
    total_tests_taken: int
    total_questions_solved: int
    total_correct_answers: int
    overall_accuracy_percentage: float
    total_score_earned: float
    highest_streak: int
    subject_mastery: List[SubjectMastery]
    recent_sessions: List[RecentSessionSummary]
    ai_study_recommendation: str
    recommended_topic: Optional[str] = None
    rank_climb_profile: Optional[Dict[str, Any]] = None

class SessionReviewQuestion(BaseModel):
    """Full question review with candidate's choice vs correct answer and explanation."""
    index: int
    id: str
    subject: str
    topic: str
    difficulty: str
    question_text: str
    options: List[Dict[str, str]]
    selected_option_id: Optional[str] = None
    correct_option_id: str
    is_correct: bool
    is_unattempted: bool
    marks_obtained: float
    explanation: str

class SessionReviewResponse(BaseModel):
    """Detailed question-by-question review of any completed exam simulation or practice drill."""
    session_id: str
    exam_id: str
    exam_title: str
    mode: str
    started_at: str
    submitted_at: Optional[str] = None
    total_questions: int
    correct_count: int
    wrong_count: int
    unattempted_count: int
    score: float
    total_marks: float
    accuracy_percentage: float
    questions: List[SessionReviewQuestion]
