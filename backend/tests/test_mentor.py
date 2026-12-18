"""Tests for Mentor Dashboard, Program Details, and Learner Progress endpoints."""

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


def test_mentor_dashboard_details_and_progress(client: TestClient) -> None:
    """Verify mentor analytics endpoints compute real metrics and enforce RBAC."""
    _mentor, m_token = _register(client, "Mentor Ana", "ana@tb.dev", "Pass1234!", "mentor")
    learner, l_token = _register(client, "Learner Ben", "ben@tb.dev", "Pass1234!", "learner")

    # Learner cannot access mentor dashboard
    assert client.get("/api/mentor/dashboard", headers=_headers(l_token)).status_code == 403

    # Create program with difficulty_level
    prog = client.post(
        "/api/programs",
        headers=_headers(m_token),
        json={
            "title": "Critical Reasoning Lab",
            "description": "Structured argumentation and evidence evaluation.",
            "learning_goal": "Identify logical fallacies and build sound arguments.",
            "evaluation_criteria": "Clarity, evidence quality, and synthesis.",
            "duration_days": 14,
            "difficulty_level": "advanced",
            "status": "active",
        },
    ).json()
    assert prog["difficulty_level"] == "advanced"

    # Add 2 activities
    act1 = client.post(
        "/api/activities",
        headers=_headers(m_token),
        json={
            "program_id": prog["id"],
            "title": "Argument Deconstruction",
            "instructions": "Break down the sample op-ed into premises.",
            "activity_type": "case_study",
            "difficulty": "intermediate",
            "sequence_number": 1,
        },
    ).json()
    act2 = client.post(
        "/api/activities",
        headers=_headers(m_token),
        json={
            "program_id": prog["id"],
            "title": "Counterargument Synthesis",
            "instructions": "Write a steelman counterargument.",
            "activity_type": "reflection",
            "difficulty": "advanced",
            "sequence_number": 2,
        },
    ).json()

    # Enroll learner by email
    enroll_res = client.post(
        f"/api/mentor/programs/{prog['id']}/enroll",
        headers=_headers(m_token),
        json={"email": learner["email"]},
    )
    assert enroll_res.status_code == 201

    # Learner submits both activities; mentor evaluates both with improving scores
    r1 = client.post(
        "/api/responses",
        headers=_headers(l_token),
        json={"activity_id": act1["id"], "answer": "Premise 1 and Premise 2."},
    ).json()
    r2 = client.post(
        "/api/responses",
        headers=_headers(l_token),
        json={"activity_id": act2["id"], "answer": "Steelman perspective."},
    ).json()

    client.post(
        "/api/evaluations",
        headers=_headers(m_token),
        json={
            "response_id": r1["id"],
            "reasoning_score": 72.0,
            "clarity_score": 75.0,
            "creativity_score": 78.0,
            "strengths": "Clear premise extraction",
            "improvement_areas": "Add explicit counter-examples",
            "feedback": "Good start.",
        },
    )
    client.post(
        "/api/evaluations",
        headers=_headers(m_token),
        json={
            "response_id": r2["id"],
            "reasoning_score": 90.0,
            "clarity_score": 92.0,
            "creativity_score": 88.0,
            "strengths": "Strong steelman framing",
            "improvement_areas": "Quantify trade-offs",
            "feedback": "Noticeable improvement.",
        },
    )

    # 1. Dashboard metrics
    dash_res = client.get("/api/mentor/dashboard", headers=_headers(m_token))
    assert dash_res.status_code == 200
    dash = dash_res.json()
    assert dash["total_programs"] == 1
    assert dash["active_programs"] == 1
    assert dash["total_enrolled_learners"] == 1
    assert dash["average_learner_progress"] == 100.0
    assert dash["average_score"] == 82.5
    assert len(dash["progress_overview"]) == 1
    assert len(dash["recent_activity"]) >= 2

    # 2. Program details
    details_res = client.get(
        f"/api/mentor/programs/{prog['id']}/details",
        headers=_headers(m_token),
    )
    assert details_res.status_code == 200
    details = details_res.json()
    assert details["overall_completion_percentage"] == 100.0
    assert len(details["activities"]) == 2
    assert len(details["enrolled_learners"]) == 1
    assert details["enrolled_learners"][0]["learner_name"] == "Learner Ben"

    # 3. Learner progress report with AI summary & trend
    progress_res = client.get(
        f"/api/mentor/learners/progress?program_id={prog['id']}",
        headers=_headers(m_token),
    )
    assert progress_res.status_code == 200
    reports = progress_res.json()
    assert len(reports) == 1
    report = reports[0]
    assert report["improvement_trend"] == "improving"
    assert report["average_score"] == 82.5
    assert "Clear premise extraction" in report["strengths"]
    assert "Learner Ben" in report["ai_summary"]
