# tests/test_blueprints.py
# Unit tests for Blueprint Store and Blueprint Service (General & Gujarat Nursing Tracks).

import pytest
from config.blueprint_store import load_all_blueprints, get_blueprint, list_blueprint_summaries
from agent.Blueprint_Manager.service import blueprint_service
from constants import (
    EXAM_GPSC_CLASS_1_2,
    EXAM_GSSSB_CCE,
    EXAM_GPSSB_TALATI,
    EXAM_POLICE_CONSTABLE,
    EXAM_TET_TAT,
    EXAM_GSSSB_STAFF_NURSE,
    EXAM_GPSSB_FHW,
    EXAM_MUNICIPAL_STAFF_NURSE,
    EXAM_GPSC_NURSING_TUTOR,
)

def test_load_all_blueprints():
    bps = load_all_blueprints()
    assert len(bps) >= 9
    # General Exams
    assert EXAM_GPSC_CLASS_1_2 in bps
    assert EXAM_GSSSB_CCE in bps
    assert EXAM_GPSSB_TALATI in bps
    assert EXAM_POLICE_CONSTABLE in bps
    assert EXAM_TET_TAT in bps
    # Gujarat Nursing Exams
    assert EXAM_GSSSB_STAFF_NURSE in bps
    assert EXAM_GPSSB_FHW in bps
    assert EXAM_MUNICIPAL_STAFF_NURSE in bps
    assert EXAM_GPSC_NURSING_TUTOR in bps

def test_staff_nurse_blueprint_structure():
    bp = get_blueprint(EXAM_GSSSB_STAFF_NURSE)
    assert bp is not None
    assert bp.total_questions == 200
    assert bp.total_marks == 200.0
    assert bp.rules.negative_marking == 0.25
    assert len(bp.subjects) >= 8

def test_fhw_blueprint_structure():
    bp = get_blueprint(EXAM_GPSSB_FHW)
    assert bp is not None
    assert bp.total_questions == 200
    assert bp.rules.negative_marking == 0.25
    # Has Maternal & Child health and Gujarat schemes
    subject_ids = [s.id for s in bp.subjects]
    assert "maternal_child_health_midwifery" in subject_ids
    assert "gujarat_flagship_health_schemes" in subject_ids

def test_gpsc_nursing_tutor_blueprint():
    bp = get_blueprint(EXAM_GPSC_NURSING_TUTOR)
    assert bp is not None
    assert bp.total_questions == 300
    assert bp.total_marks == 300.0
    assert bp.rules.negative_marking == 0.33

def test_allocation_planning_staff_nurse():
    tasks = blueprint_service.create_question_allocation_plan(
        exam_id=EXAM_GSSSB_STAFF_NURSE,
        mode="official",
        chunk_size=5
    )
    assert len(tasks) > 0
    total_q = sum(t["count"] for t in tasks)
    assert total_q == 200

def test_custom_allocation_planning():
    tasks = blueprint_service.create_question_allocation_plan(
        exam_id=EXAM_GSSSB_STAFF_NURSE,
        mode="custom",
        target_total_questions=25,
        chunk_size=5
    )
    assert len(tasks) > 0
    total_q = sum(t["count"] for t in tasks)
    assert total_q == 25
