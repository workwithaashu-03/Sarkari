# config/blueprint_store.py
# Blueprint store and caching layer for all Gujarat state government exams.

from __future__ import annotations

import os
import glob
import json
from typing import Dict, List, Optional
from model.blueprint_schema import ExamBlueprint, BlueprintSummary
from config.logger import logger

_BLUEPRINT_CACHE: Dict[str, ExamBlueprint] = {}

def get_blueprint_data_dir() -> str:
    """Returns the absolute path to the blueprint JSON definitions directory."""
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_dir, "agent", "Blueprint_Manager", "data")

def load_all_blueprints() -> Dict[str, ExamBlueprint]:
    """Loads all JSON exam blueprints from agent/Blueprint_Manager/data/ into memory cache."""
    global _BLUEPRINT_CACHE
    data_dir = get_blueprint_data_dir()
    if not os.path.exists(data_dir):
        logger.warning(f"Blueprint directory not found at: {data_dir}")
        return {}

    json_files = glob.glob(os.path.join(data_dir, "*.json"))
    loaded = {}
    for file_path in json_files:
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                raw_data = json.load(f)
                blueprint = ExamBlueprint.model_validate(raw_data)
                loaded[blueprint.exam_id] = blueprint
        except Exception as e:
            logger.error(f"Failed to load exam blueprint from {file_path}: {e}")

    _BLUEPRINT_CACHE.update(loaded)
    logger.info(f"Loaded {len(_BLUEPRINT_CACHE)} exam blueprints into cache: {list(_BLUEPRINT_CACHE.keys())}")
    return _BLUEPRINT_CACHE

def register_custom_blueprint(blueprint: ExamBlueprint) -> None:
    """Safely registers a dynamic in-memory custom blueprint into the global store."""
    global _BLUEPRINT_CACHE
    if not _BLUEPRINT_CACHE:
        load_all_blueprints()
    _BLUEPRINT_CACHE[blueprint.exam_id] = blueprint

def get_blueprint(exam_id: str) -> Optional[ExamBlueprint]:
    """Retrieves an exam blueprint by its exam_id."""
    if not _BLUEPRINT_CACHE:
        load_all_blueprints()
    return _BLUEPRINT_CACHE.get(exam_id)

def list_blueprint_summaries() -> List[BlueprintSummary]:
    """Returns summary metadata for all supported exams."""
    if not _BLUEPRINT_CACHE:
        load_all_blueprints()

    summaries: List[BlueprintSummary] = []
    for bp in _BLUEPRINT_CACHE.values():
        summaries.append(
            BlueprintSummary(
                exam_id=bp.exam_id,
                title=bp.title,
                title_gu=bp.title_gu,
                conducting_body=bp.conducting_body,
                notification_cycle=bp.notification_cycle,
                department=getattr(bp, "department", None) or "nursing",
                total_questions=bp.total_questions,
                total_marks=bp.total_marks,
                duration_minutes=bp.rules.duration_minutes,
                negative_marking=bp.rules.negative_marking,
                supported_languages=bp.supported_languages,
                subject_count=len(bp.subjects),
            )
        )
    return summaries
