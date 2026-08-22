# tests/test_routes.py
# API Route integration tests for Gujarat General & Nursing Exam Practice Agent.

import pytest
from fastapi.testclient import TestClient
from Route import app

client = TestClient(app)

def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["data"]["status"] == "healthy"
    assert data["data"]["supported_exams_count"] >= 9

def test_list_blueprints_endpoint():
    response = client.get("/api/v1/blueprints")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert len(data["data"]) >= 9
    exam_ids = [e["exam_id"] for e in data["data"]]
    assert "gsssb_staff_nurse" in exam_ids
    assert "gpssb_fhw_anm" in exam_ids
    assert "amc_smc_staff_nurse" in exam_ids
    assert "gpsc_nursing_tutor" in exam_ids

def test_get_staff_nurse_blueprint_detail():
    response = client.get("/api/v1/blueprints/gsssb_staff_nurse")
    assert response.status_code == 200
    data = response.json()
    assert data["data"]["exam_id"] == "gsssb_staff_nurse"
    assert data["data"]["total_questions"] == 200
    assert data["data"]["rules"]["negative_marking"] == 0.25

def test_get_fhw_topic_hierarchy():
    response = client.get("/api/v1/blueprints/gpssb_fhw_anm/topics")
    assert response.status_code == 200
    data = response.json()
    assert len(data["data"]["subjects"]) > 0

def test_staff_nurse_simulation_endpoint():
    payload = {
        "user_id": "nurse_candidate_1",
        "exam_id": "gsssb_staff_nurse",
        "language": "en",
        "difficulty": "medium",
        "custom_question_count": 5
    }
    response = client.post("/api/v1/exam/simulation/start", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    session_id = data["data"]["session_id"]
    questions = data["data"]["questions"]
    assert len(questions) == 5

    # Test auto-save answer
    save_payload = {
        "session_id": session_id,
        "question_id": questions[0]["id"],
        "selected_option_id": "A",
        "time_spent_seconds": 15,
        "is_marked_for_review": False
    }
    save_resp = client.post("/api/v1/exam/simulation/save-answer", json=save_payload)
    assert save_resp.status_code == 200

    # Test submit exam
    submit_payload = {
        "session_id": session_id,
        "answers": {questions[0]["id"]: "A"}
    }
    sub_resp = client.post("/api/v1/exam/simulation/submit", json=submit_payload)
    assert sub_resp.status_code == 200
    report = sub_resp.json()["data"]
    assert report["status"] == "submitted"
    assert report["total_questions"] == 5
    assert len(report["questions_evaluation"]) == 5

def test_fhw_practice_drill_endpoints():
    start_payload = {
        "user_id": "test_fhw_api",
        "exam_id": "gpssb_fhw_anm",
        "subject": "Gujarat State Flagship Health Welfare Schemes",
        "topic": "PMJAY-MAA Yojana",
        "difficulty": "medium",
        "language": "gu",
        "question_count": 3
    }
    response = client.post("/api/v1/exam/practice/start", json=start_payload)
    assert response.status_code == 200
    data = response.json()["data"]
    session_id = data["session_id"]
    first_q = data["first_question"]

    # Submit answer
    ans_payload = {
        "session_id": session_id,
        "question_id": first_q["id"],
        "selected_option_id": "A",
        "time_spent_seconds": 10
    }
    ans_resp = client.post("/api/v1/exam/practice/submit-answer", json=ans_payload)
    assert ans_resp.status_code == 200
    ans_data = ans_resp.json()["data"]
    assert ans_data["explanation"] != ""

    # End practice
    end_resp = client.post("/api/v1/exam/practice/end", json={"session_id": session_id})
    assert end_resp.status_code == 200
