# model/rank_climb_schema.py
# Pydantic v2 schemas for Sarkari Safar Rank Climb gamification engine.

from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from model.question_schema import PublicQuestion


class RankTier(BaseModel):
    """Represents a single tier in the Sarkari rank ladder."""
    index: int
    name: str
    name_gu: str
    xp_required: int
    badge: str
    description: str


class UserXPProfile(BaseModel):
    """Current XP standing and rank progress for a candidate."""
    user_id: str
    total_xp: int = 0
    rank_index: int = 0
    rank_name: str
    rank_name_gu: str
    rank_badge: str
    next_rank_name: Optional[str] = None
    next_rank_xp: Optional[int] = None
    xp_needed_for_next: Optional[int] = None
    progress_percentage: float = 0.0
    all_time_best_streak: int = 0
    total_sessions_played: int = 0
    last_session_date: Optional[str] = None


class RankClimbStartRequest(BaseModel):
    """Request to begin a 10-question timed Rank Climb round."""
    exam_id: str = Field(..., description="Target exam blueprint ID (e.g. gsssb_staff_nurse, gpsc_class_1_2)")
    language: str = Field("gu", description="Language preference: 'gu' or 'en'")
    question_count: int = Field(10, ge=5, le=20, description="Number of questions in the round")


class RankClimbStartResponse(BaseModel):
    """Payload returned when a new Rank Climb round is initialized."""
    session_id: str
    exam_id: str
    exam_title: str
    current_index: int
    total_questions: int
    first_question: PublicQuestion
    xp_profile: UserXPProfile
    time_limit_per_question_seconds: int = 15


class RankClimbAnswerRequest(BaseModel):
    """Request to submit an instant answer under the countdown timer."""
    session_id: str
    question_id: str
    selected_option_id: str = Field(..., description="'A', 'B', 'C', 'D' or 'TIMEOUT'")
    time_spent_seconds: float = Field(..., ge=0.0, le=60.0, description="Elapsed seconds on client timer")


class RankClimbAnswerResponse(BaseModel):
    """Evaluation response with XP computation, speed bonus, streak bonus, and rank-up detection."""
    question_id: str
    is_correct: bool
    correct_option_id: str
    explanation: str
    base_xp: int
    speed_bonus_xp: int
    streak_bonus_xp: int
    penalty_xp: int
    net_xp_gained: int
    current_streak: int
    is_best_streak: bool
    total_xp_now: int
    rank_up: bool
    old_rank_name: Optional[str] = None
    new_rank_name: Optional[str] = None
    new_rank_badge: Optional[str] = None
    next_question: Optional[PublicQuestion] = None
    next_index: int
    total_questions: int
    is_round_completed: bool


class RankClimbEndResponse(BaseModel):
    """Final summary when a 10-question Rank Climb round is completed."""
    session_id: str
    exam_id: str
    exam_title: str
    total_questions: int
    correct_count: int
    wrong_count: int
    accuracy_percentage: float
    best_streak_this_session: int
    round_xp_gained: int
    round_xp_penalty: int
    net_round_xp: int
    total_xp_now: int
    final_rank_name: str
    final_rank_name_gu: str
    final_rank_badge: str
    next_rank_name: Optional[str] = None
    xp_to_next_rank: Optional[int] = None
    rank_ups_achieved: int = 0
    xp_profile: UserXPProfile


class LeaderboardEntry(BaseModel):
    """Leaderboard entry showing top candidate ranks."""
    rank_position: int
    user_id: str
    name: str
    total_xp: int
    rank_name: str
    rank_badge: str
    all_time_best_streak: int
    total_sessions_played: int


class RankClimbLeaderboardResponse(BaseModel):
    """List of top candidates on the Sarkari Safar Rank Climb leaderboard."""
    leaderboard: List[LeaderboardEntry]
    user_standing: Optional[LeaderboardEntry] = None
    total_players: int = 0
