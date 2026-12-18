"""Tests for Learner Dashboard, Join Program, Workspace, AI Feedback, and Progress."""

from fastapi.testclient import TestClient


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _register(client: TestClient, name: str, email: str, password: str, role: str) -> tuple[dict, str]:
    res = client.post(
        "/api/auth/register",
        json={"name": name, "email": email, "password": password, "role": role},
    )
    assert res.status_code == 201
    body = res.json()
    return body["user"], body["access_token"]


def test_learner_join_submit_feedback_and_progress(client: TestClient) -> None:
    """Verify full learner workflow including invitation code, duplicate guard, and AI feedback."""
    _mentor, m_token = _register(client, "Mentor Sam", "sam@tb.dev", "Pass1234!", "mentor")
    _learner1, l1_token = _register(client, "Learner Mia", "mia@tb.dev", "Pass1234!", "learner")
    _learner2, l2_token = _register(client, "Learner Leo", "leo@tb.dev", "Pass1234!", "learner")

    # Mentor cannot access learner endpoints
    assert client.get("/api/learner/home", headers=_headers(m_token)).status_code == 403

    # Mentor creates an active program (receives invitation_code)
    prog = client.post(
        "/api/programs",
        headers=_headers(m_token),
        json={
            "title": "Structured Problem Solving",
            "description": "Learn to decompose complex problems.",
            "learning_goal": "Formulate clear hypotheses and test assumptions.",
            "evaluation_criteria": "Reasoning depth, clarity, and examples.",
            "duration_days": 14,
            "difficulty_level": "intermediate",
            "status": "active",
        },
    ).json()
    invite_code = prog["invitation_code"]
    assert invite_code.startswith("TB-")

    # Mentor adds an activity with a due_date
    act = client.post(
        "/api/activities",
        headers=_headers(m_token),
        json={
            "program_id": prog["id"],
            "title": "Root Cause Analysis",
            "instructions": "Identify the root cause of a recurring bottleneck and explain why.",
            "activity_type": "reflection",
            "difficulty": "intermediate",
            "sequence_number": 1,
            "due_date": "2026-12-30T18:00:00Z",
        },
    ).json()

    # Invalid invitation code -> 404
    bad_join = client.post(
        "/api/learner/programs/join",
        headers=_headers(l1_token),
        json={"invitation_code": "TB-INVALID"},
    )
    assert bad_join.status_code == 404

    # Valid join -> 201, excludes mentor_id
    join_res = client.post(
        "/api/learner/programs/join",
        headers=_headers(l1_token),
        json={"invitation_code": invite_code.lower()},
    )
    assert join_res.status_code == 201
    joined_prog = join_res.json()
    assert joined_prog["id"] == prog["id"]
    assert "mentor_id" not in joined_prog

    # Duplicate join -> 409
    dup_join = client.post(
        "/api/learner/programs/join",
        headers=_headers(l1_token),
        json={"invitation_code": invite_code},
    )
    assert dup_join.status_code == 409

    # List activities in sequence
    acts_res = client.get("/api/learner/activities", headers=_headers(l1_token))
    assert acts_res.status_code == 200
    acts = acts_res.json()
    assert len(acts) == 1
    assert acts[0]["is_completed"] is False
    assert acts[0]["due_date"] is not None

    # Submit answer in workspace -> 201 with immediate AI evaluation
    submit_res = client.post(
        f"/api/learner/activities/{act['id']}/submit",
        headers=_headers(l1_token),
        json={
            "answer": (
                "The bottleneck occurs because handoffs lack clear ownership. "
                "For example, two teams review the same ticket twice, which doubles cycle time."
            )
        },
    )
    assert submit_res.status_code == 201
    submitted = submit_res.json()
    ev = submitted["evaluation"]
    assert ev["reasoning_score"] > 0
    assert ev["clarity_score"] > 0
    assert ev["creativity_score"] > 0
    assert ev["total_score"] > 0
    assert len(ev["actionable_suggestions"]) >= 1
    assert ev["suggested_next_step"]

    # Prevent accidental duplicate submission -> 409
    dup_submit = client.post(
        f"/api/learner/activities/{act['id']}/submit",
        headers=_headers(l1_token),
        json={"answer": "Accidental second submit"},
    )
    assert dup_submit.status_code == 409

    # Learner 2 cannot view Learner 1's AI feedback -> 403
    assert (
        client.get(
            f"/api/learner/evaluations/{ev['evaluation_id']}",
            headers=_headers(l2_token),
        ).status_code
        == 403
    )

    # Learner Home & My Progress reflect real DB state
    home_res = client.get("/api/learner/home", headers=_headers(l1_token))
    assert home_res.status_code == 200
    home = home_res.json()
    assert home["assigned_activities_count"] == 1
    assert home["completed_activities_count"] == 1
    assert home["average_score"] == ev["total_score"]
    assert len(home["recent_feedback"]) == 1

    progress_res = client.get("/api/learner/progress", headers=_headers(l1_token))
    assert progress_res.status_code == 200
    progress = progress_res.json()
    assert progress["completed_activities_count"] == 1
    assert progress["average_score"] == ev["total_score"]
    assert len(progress["score_history"]) == 1
