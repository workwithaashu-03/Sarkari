# agent/Question_Generator_Agent/state.py
# LangGraph state definitions for Map-Reduce chunked question generation.

from __future__ import annotations

import operator
from typing import Annotated, Any, Dict, List, Optional
from typing_extensions import TypedDict
from model.question_schema import MCQQuestion

class ChunkTask(TypedDict):
    """Payload sent to an individual parallel topic worker."""
    chunk_index: int
    exam_id: str
    subject_id: str
    subject_name: str
    subject_name_gu: Optional[str]
    topic_id: str
    topic_name: str
    count: int
    marks_per_q: float
    negative_marks: float
    language: str
    difficulty: str
    custom_topics: Optional[List[str]]
    custom_focus_text: Optional[str]
    grounding_notes: Optional[str]
    assigned_angle: Optional[str]
    total_chunks: Optional[int]

class TopicWorkerOutput(TypedDict):
    """Result returned by a single topic worker."""
    chunk_index: int
    subject: str
    topic: str
    questions: List[Dict[str, Any]]
    tokens: Dict[str, int]
    error: Optional[str]

class OverallGeneratorState(TypedDict):
    """Overall state for the LangGraph question generator graph."""
    # Inputs
    exam_id: str
    mode: str
    language: str
    difficulty: str
    total_questions: Optional[int]
    chunk_size: int
    subject_overrides: Optional[Dict[str, int]]
    request_id: Optional[str]
    custom_topics: Optional[List[str]]
    custom_topics_text: Optional[str]
    grounding_notes: Optional[str]

    # Intermediary planning state
    chunk_tasks: List[ChunkTask]

    # Map-Reduce collected results (appended via operator.add)
    worker_outputs: Annotated[List[TopicWorkerOutput], operator.add]

    # Final assembled output
    final_questions: List[MCQQuestion]
    total_generated: int
    tokens_used: Dict[str, Any]
    error: Optional[str]
