"""Tests for Mentor and Learner Analytics endpoints."""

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


def test_empty_analytics_handled_gracefully(client: TestClient) -> None:
    """Verify empty datasets return clean zero/empty analytics without errors."""
    _m, m_token = _register(client, "Empty Mentor", "em@tb.dev", "Pass1234!", "mentor")
    _l, l_token = _register(client, "Empty Learner", "el@tb.dev", "Pass1234!", "learner")

    m_res = client.get("/api/mentor/analytics", headers=_headers(m_token))
    assert m_res.status_code == 200
    m_data = m_res.json()
    assert m_data["total_enrolled_learners"] == 0
    assert m_data["activity_completion_rate"] == 0.0
    assert m_data["average_evaluation_score"] is None
    assert m_data["criteria_breakdown"] == []
    assert m_data["score_progression"] == []

    l_res = client.get("/api/learner/analytics", headers=_headers(l_token))
    assert l_res.status_code == 200
    l_data = l_res.json()
    assert l_data["has_submissions"] is False
    assert l_data["activities_completed"] == 0
    assert l_data["activities_remaining"] == 0
    assert l_data["improvement_over_time"] == "Insufficient Data"
    assert l_data["criteria_performance"] == []


def test_mentor_and_learner_analytics_real_data_and_rbac(client: TestClient) -> None:
    """Verify analytics aggregate real DB records and enforce mentor/learner isolation."""
    _m1, m1_token = _register(client, "Mentor 1", "m1_an@tb.dev", "Pass1234!", "mentor")
    _m2, m2_token = _register(client, "Mentor 2", "m2_an@tb.dev", "Pass1234!", "mentor")
    l1, l1_token = _register(client, "Learner 1", "l1_an@tb.dev", "Pass1234!", "learner")
    _l2, l2_token = _register(client, "Learner 2", "l2_an@tb.dev", "Pass1234!", "learner")

    # RBAC checks
    assert client.get("/api/mentor/analytics", headers=_headers(l1_token)).status_code == 403
    assert client.get("/api/learner/analytics", headers=_headers(m1_token)).status_code == 403

    prog = client.post(
        "/api/programs",
        headers=_headers(m1_token),
        json={
            "title": "Analytics Program",
            "description": "Desc",
            "learning_goal": "Goal",
            "evaluation_criteria": "Reasoning, Clarity, Creativity",
            "duration_days": 14,
            "difficulty_level": "intermediate",
            "status": "active",
        },
    ).json()

    a1 = client.post(
        "/api/activities",
        headers=_headers(m1_token),
        json={
            "program_id": prog["id"],
            "title": "Act 1",
            "instructions": "Explain clearly.",
            "activity_type": "reflection",
            "difficulty": "beginner",
            "sequence_number": 1,
        },
    ).json()
    a2 = client.post(
        "/api/activities",
        headers=_headers(m1_token),
        json={
            "program_id": prog["id"],
            "title": "Act 2",
            "instructions": "Analyze trade-offs.",
            "activity_type": "case_study",
            "difficulty": "intermediate",
            "sequence_number": 2,
        },
    ).json()

    client.post(
        f"/api/mentor/programs/{prog['id']}/enroll",
        headers=_headers(m1_token),
        json={"email": l1["email"]},
    )

    # Learner 1 submits Activity 1 only (1 completed, 1 remaining)
    client.post(
        f"/api/learner/activities/{a1['id']}/submit",
        headers=_headers(l1_token),
        json={
            "answer": (
                "Because the queue lacks triage, urgent issues wait behind minor tasks. "
                "For example, separating urgent bugs cuts wait time."
            )
        },
    )

    # Mentor 1 analytics
    m1_res = client.get("/api/mentor/analytics", headers=_headers(m1_token))
    assert m1_res.status_code == 200
    m1_data = m1_res.json()
    assert m1_data["total_enrolled_learners"] == 1
    assert m1_data["activity_completion_rate"] == 50.0
    assert m1_data["average_evaluation_score"] is not None
    assert len(m1_data["criteria_breakdown"]) == 3
    assert len(m1_data["score_progression"]) == 1
    assert m1_data["program_performance"][0]["completion_rate"] == 50.0

    # Mentor 2 cannot see Mentor 1's program or learners
    assert (
        client.get(
            f"/api/mentor/analytics?program_id={prog['id']}",
            headers=_headers(m2_token),
        ).status_code
        == 403
    )
    assert client.get("/api/mentor/analytics", headers=_headers(m2_token)).json()["total_enrolled_learners"] == 0

    # Learner 1 analytics
    l1_res = client.get("/api/learner/analytics", headers=_headers(l1_token))
    assert l1_res.status_code == 200
    l1_data = l1_res.json()
    assert l1_data["has_submissions"] is True
    assert l1_data["activities_completed"] == 1
    assert l1_data["activities_remaining"] == 1
    assert l1_data["completion_rate"] == 50.0
    assert len(l1_data["criteria_performance"]) == 3
    assert len(l1_data["personal_recommendations"]) >= 1

    # Learner 2 sees only their own empty analytics
    l2_data = client.get("/api/learner/analytics", headers=_headers(l2_token)).json()
    assert l2_data["has_submissions"] is False
    assert l2_data["activities_completed"] == 0

    # Learner 1 submits Activity 2 -> 100% completion
    client.post(
        f"/api/learner/activities/{a2['id']}/submit",
        headers=_headers(l1_token),
        json={"answer": "Trade-off analysis: speed vs accuracy because latency impacts users."},
    )
    l1_after = client.get("/api/learner/analytics", headers=_headers(l1_token)).json()
    assert l1_after["activities_completed"] == 2
    assert l1_after["activities_remaining"] == 0
    assert l1_after["completion_rate"] == 100.0
    assert len(l1_after["score_history"]) == 2
