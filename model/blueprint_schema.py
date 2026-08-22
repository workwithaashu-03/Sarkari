# model/blueprint_schema.py
# Pydantic schemas for Exam Blueprints, Subject Distributions, and Syllabus Taxonomies.

from __future__ import annotations

from typing import Dict, List, Optional
from pydantic import BaseModel, Field

class TopicNode(BaseModel):
    """A specific topic within a subject."""
    id: str = Field(..., description="Unique slug for topic, e.g., 'solanki_dynasty'")
    name: str = Field(..., description="Display name in English")
    name_gu: Optional[str] = Field(None, description="Display name in Gujarati")
    weightage_hint: Optional[str] = Field(None, description="High/Medium/Low priority tag")

class SubjectBlueprint(BaseModel):
    """Subject configuration within an exam."""
    id: str = Field(..., description="Subject identifier e.g. 'gujarat_history'")
    name: str = Field(..., description="Subject name e.g. 'Gujarat History and Culture'")
    name_gu: Optional[str] = Field(None, description="Gujarati name e.g. 'ગુજરાતનો ઇતિહાસ અને સંસ્કૃતિ'")
    default_question_count: int = Field(..., description="Default count of questions in official pattern")
    marks_per_question: float = Field(1.0, description="Marks per question")
    topics: List[TopicNode] = Field(default_factory=list, description="Taxonomy topics under this subject")

class ExamRuleConfig(BaseModel):
    """Rules and grading mechanics for an exam."""
    negative_marking: float = Field(0.25, description="Fraction of mark deducted per wrong answer (e.g. 0.25 or 0.33)")
    marks_per_correct: float = Field(1.0, description="Marks awarded per correct answer")
    unattempted_penalty: float = Field(0.0, description="Penalty for unattempted questions (usually 0.0)")
    duration_minutes: int = Field(60, description="Total official duration in minutes")
    pass_percentage: Optional[float] = Field(40.0, description="Passing percentage threshold")

class ExamBlueprint(BaseModel):
    """Full blueprint specification for a Gujarat State Exam."""
    exam_id: str = Field(..., description="Unique exam slug, e.g. 'gpsc_class_1_2'")
    title: str = Field(..., description="Official title of the exam")
    title_gu: Optional[str] = Field(None, description="Official title in Gujarati")
    conducting_body: str = Field(..., description="Conducting Board / Commission, e.g. 'GPSC' / 'GSSSB'")
    notification_cycle: str = Field("2025-26", description="Notification cycle / year")
    version: str = Field("1.0", description="Blueprint schema version")
    stage: str = Field("prelims", description="Exam stage, e.g. 'prelims', 'mains'")
    total_questions: int = Field(..., description="Total official question count")
    total_marks: float = Field(..., description="Total marks")
    rules: ExamRuleConfig = Field(..., description="Grading and timing rules")
    department: Optional[str] = Field("nursing", description="Department category slug, e.g. 'nursing', 'administrative', 'teaching'")
    supported_languages: List[str] = Field(default_factory=lambda: ["gu", "en"], description="Allowed mediums")
    subjects: List[SubjectBlueprint] = Field(..., description="List of subjects in the syllabus")

class BlueprintSummary(BaseModel):
    """Summary overview of an exam blueprint for listing APIs."""
    exam_id: str
    title: str
    title_gu: Optional[str] = None
    conducting_body: str
    notification_cycle: str
    department: Optional[str] = None
    total_questions: int
    total_marks: float
    duration_minutes: int
    negative_marking: float
    supported_languages: List[str]
    subject_count: int
