# tests/test_exam_engine.py
# Unit tests for Exam Simulation & Practice Drill Services (General + Nursing).

import pytest
import asyncio
from config.database import init_database
from config.blueprint_store import load_all_blueprints
from model.question_schema import (
    ExamStartRequest,
    ExamSaveAnswerRequest,
    ExamSubmitRequest,
    PracticeStartRequest,
    PracticeAnswerRequest,
)
from agent.Exam_Engine.simulation_service import simulation_service
from agent.Exam_Engine.practice_service import practice_service
from constants import EXAM_GPSC_CLASS_1_2, EXAM_GSSSB_STAFF_NURSE, EXAM_GPSSB_FHW

@pytest.mark.asyncio
async def test_exam_simulation_general_flow():
    await init_database()
    load_all_blueprints()

    # 1. Start Exam Simulation with 5 questions
    start_req = ExamStartRequest(
        user_id="test_candidate_1",
        exam_id=EXAM_GPSC_CLASS_1_2,
        language="gu",
        difficulty="medium",
        custom_question_count=5
    )
    start_resp = await simulation_service.start_exam(start_req)
    assert start_resp.session_id.startswith("sim_")
    assert start_resp.total_questions == 5
    assert len(start_resp.questions) == 5

    # Check that public questions have NO correct_option_id or explanation
    first_q = start_resp.questions[0]
    assert not hasattr(first_q, "correct_option_id")
    assert not hasattr(first_q, "explanation")

    # 2. Save an answer
    save_req = ExamSaveAnswerRequest(
        session_id=start_resp.session_id,
        question_id=first_q.id,
        selected_option_id="A",
        time_spent_seconds=20
    )
    save_resp = await simulation_service.save_answer(save_req)
    assert save_resp["status"] == "saved"

    # 3. Submit Exam
    submit_req = ExamSubmitRequest(
        session_id=start_resp.session_id,
        answers={first_q.id: "A"}
    )
    report = await simulation_service.submit_exam(submit_req)
    assert report.session_id == start_resp.session_id
    assert report.status == "submitted"
    assert report.total_questions == 5
    assert len(report.questions_evaluation) == 5
    assert len(report.subject_breakdown) > 0

@pytest.mark.asyncio
async def test_staff_nurse_simulation_flow():
    await init_database()
    load_all_blueprints()

    # Start Staff Nurse Exam Simulation (5 questions test)
    start_req = ExamStartRequest(
        user_id="test_nurse_101",
        exam_id=EXAM_GSSSB_STAFF_NURSE,
        language="en",
        difficulty="medium",
        custom_question_count=5
    )
    start_resp = await simulation_service.start_exam(start_req)
    assert start_resp.session_id.startswith("sim_")
    assert start_resp.total_questions == 5
    assert start_resp.negative_marking == 0.25

    # Submit test
    first_q = start_resp.questions[0]
    submit_req = ExamSubmitRequest(
        session_id=start_resp.session_id,
        answers={first_q.id: "A"}
    )
    report = await simulation_service.submit_exam(submit_req)
    assert report.session_id == start_resp.session_id
    assert report.negative_marking_rule == 0.25
    assert len(report.questions_evaluation) == 5

@pytest.mark.asyncio
async def test_fhw_practice_drill_flow():
    await init_database()
    load_all_blueprints()

    # Start FHW Practice Drill on Maternal Health / Gujarat Schemes
    start_req = PracticeStartRequest(
        user_id="test_fhw_user",
        exam_id=EXAM_GPSSB_FHW,
        subject="Gujarat State Flagship Health Welfare Schemes",
        topic="PMJAY-MAA Yojana",
        difficulty="medium",
        language="gu",
        question_count=3
    )
    session_data = await practice_service.start_practice(start_req)
    assert session_data.session_id.startswith("prac_")
    assert session_data.total_questions == 3
    assert session_data.first_question is not None

    # Submit single answer (Instant zero-LLM feedback)
    ans_req = PracticeAnswerRequest(
        session_id=session_data.session_id,
        question_id=session_data.first_question.id,
        selected_option_id="A"
    )
    ans_resp = await practice_service.submit_answer(ans_req)
    assert ans_resp.session_id == session_data.session_id
    assert isinstance(ans_resp.is_correct, bool)
    assert ans_resp.explanation != ""
    assert ans_resp.total_attempted == 1

    # End Practice
    end_summary = await practice_service.end_practice(session_data.session_id)
    assert end_summary.session_id == session_data.session_id
    assert end_summary.total_questions == 3
