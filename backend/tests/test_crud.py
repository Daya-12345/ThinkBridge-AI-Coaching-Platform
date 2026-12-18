"""Database initialization and authenticated CRUD API tests for all ThinkBridge resources."""

from fastapi.testclient import TestClient
from sqlalchemy import inspect
from sqlalchemy.engine import Engine

EXPECTED_TABLES = {
    "users",
    "coaching_programs",
    "enrollments",
    "activities",
    "responses",
    "evaluations",
    "progress_records",
}


def _auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_database_tables_initialized(test_engine: Engine) -> None:
    """Verify init_db creates all 7 expected tables."""
    inspector = inspect(test_engine)
    existing_tables = set(inspector.get_table_names())
    assert EXPECTED_TABLES.issubset(existing_tables)


def test_full_coaching_workflow_crud(client: TestClient) -> None:
    """Test authenticated CRUD operations, relationships, pagination, and validation."""
    # 1. Register mentor & learner
    mentor_res = client.post(
        "/api/auth/register",
        json={
            "name": "Dr. Maya Lin",
            "email": "maya@thinkbridge.ai",
            "password": "securepassword123",
            "role": "mentor",
        },
    )
    assert mentor_res.status_code == 201
    mentor_token = mentor_res.json()["access_token"]
    mentor = mentor_res.json()["user"]
    assert "hashed_password" not in mentor
    assert mentor["role"] == "mentor"

    learner_res = client.post(
        "/api/auth/register",
        json={
            "name": "Alex Rivera",
            "email": "alex@thinkbridge.ai",
            "password": "securepassword123",
            "role": "learner",
        },
    )
    assert learner_res.status_code == 201
    learner_token = learner_res.json()["access_token"]
    learner = learner_res.json()["user"]

    # Duplicate email -> 409
    dup_user = client.post(
        "/api/auth/register",
        json={
            "name": "Duplicate",
            "email": "alex@thinkbridge.ai",
            "password": "securepassword123",
            "role": "learner",
        },
    )
    assert dup_user.status_code == 409

    # 2. CoachingPrograms: learner cannot create -> 403
    bad_prog = client.post(
        "/api/programs",
        headers=_auth_headers(learner_token),
        json={
            "title": "Invalid Program",
            "description": "Desc",
            "learning_goal": "Goal",
            "evaluation_criteria": "Criteria",
            "duration_days": 14,
        },
    )
    assert bad_prog.status_code == 403

    prog_res = client.post(
        "/api/programs",
        headers=_auth_headers(mentor_token),
        json={
            "title": "First-Principles Systems Thinking",
            "description": "Deconstruct complex problems from fundamentals.",
            "learning_goal": "Break down ambiguous problems into testable assumptions.",
            "evaluation_criteria": "Clarity, causal reasoning, and original synthesis.",
            "duration_days": 21,
            "status": "active",
        },
    )
    assert prog_res.status_code == 201
    program = prog_res.json()
    assert program["mentor_id"] == mentor["id"]

    # 3. Enrollments
    enroll_res = client.post(
        "/api/enrollments",
        headers=_auth_headers(mentor_token),
        json={"program_id": program["id"], "learner_id": learner["id"]},
    )
    assert enroll_res.status_code == 201
    enrollment = enroll_res.json()
    assert enrollment["enrollment_status"] == "active"

    # Duplicate enrollment -> 409
    dup_enroll = client.post(
        "/api/enrollments",
        headers=_auth_headers(mentor_token),
        json={"program_id": program["id"], "learner_id": learner["id"]},
    )
    assert dup_enroll.status_code == 409

    # Mentor lists enrolled learners with pagination
    learners_page = client.get(
        "/api/users?skip=0&limit=1",
        headers=_auth_headers(mentor_token),
    )
    assert learners_page.status_code == 200
    assert learners_page.json()["total"] == 1
    assert learners_page.json()["items"][0]["id"] == learner["id"]

    # 4. Activities
    act_res = client.post(
        "/api/activities",
        headers=_auth_headers(mentor_token),
        json={
            "program_id": program["id"],
            "title": "Assumption Mapping",
            "instructions": "List three hidden assumptions in your product pitch.",
            "activity_type": "reflection",
            "difficulty": "intermediate",
            "sequence_number": 1,
        },
    )
    assert act_res.status_code == 201
    activity = act_res.json()

    # Duplicate sequence number -> 409
    dup_act = client.post(
        "/api/activities",
        headers=_auth_headers(mentor_token),
        json={
            "program_id": program["id"],
            "title": "Another Activity",
            "instructions": "Instructions",
            "activity_type": "exercise",
            "difficulty": "beginner",
            "sequence_number": 1,
        },
    )
    assert dup_act.status_code == 409

    # 5. Responses (submitted by enrolled learner)
    resp_res = client.post(
        "/api/responses",
        headers=_auth_headers(learner_token),
        json={
            "activity_id": activity["id"],
            "answer": "Assumption 1: Users experience the problem weekly...",
        },
    )
    assert resp_res.status_code == 201
    learner_response = resp_res.json()
    assert learner_response["learner_id"] == learner["id"]

    # 6. Evaluations (created by owning mentor; auto-computes total_score)
    eval_res = client.post(
        "/api/evaluations",
        headers=_auth_headers(mentor_token),
        json={
            "response_id": learner_response["id"],
            "reasoning_score": 88.0,
            "clarity_score": 92.0,
            "creativity_score": 84.0,
            "strengths": "Clear causal chain and grounded assumptions.",
            "improvement_areas": "Quantify frequency assumptions with user data.",
            "feedback": "Strong first-principles breakdown; add validation metrics next.",
        },
    )
    assert eval_res.status_code == 201
    evaluation = eval_res.json()
    assert evaluation["total_score"] == 88.0

    # Duplicate evaluation -> 409
    dup_eval = client.post(
        "/api/evaluations",
        headers=_auth_headers(mentor_token),
        json={
            "response_id": learner_response["id"],
            "reasoning_score": 70.0,
            "clarity_score": 70.0,
            "creativity_score": 70.0,
            "strengths": "S",
            "improvement_areas": "I",
            "feedback": "F",
        },
    )
    assert dup_eval.status_code == 409

    # 7. ProgressRecords (created, updated, deleted by owning mentor)
    prog_rec_res = client.post(
        "/api/progress",
        headers=_auth_headers(mentor_token),
        json={
            "learner_id": learner["id"],
            "program_id": program["id"],
            "activity_id": activity["id"],
            "score": evaluation["total_score"],
        },
    )
    assert prog_rec_res.status_code == 201
    progress_record = prog_rec_res.json()
    assert progress_record["score"] == 88.0

    patch_prog = client.patch(
        f"/api/progress/{progress_record['id']}",
        headers=_auth_headers(mentor_token),
        json={"score": 91.5},
    )
    assert patch_prog.status_code == 200
    assert patch_prog.json()["score"] == 91.5

    del_prog = client.delete(
        f"/api/progress/{progress_record['id']}",
        headers=_auth_headers(mentor_token),
    )
    assert del_prog.status_code == 204
    assert (
        client.get(
            f"/api/progress/{progress_record['id']}",
            headers=_auth_headers(mentor_token),
        ).status_code
        == 404
    )
