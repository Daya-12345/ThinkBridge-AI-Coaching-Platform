"""End-to-end integration test for Workflows A, B, and C."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.services.auth_service import seed_demo_accounts


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_complete_workflows_a_b_c(client: TestClient, db_session: Session) -> None:
    """Execute Workflow A (Mentor), Workflow B (Learner), and Workflow C (Mentor review)."""
    seed_demo_accounts(db_session)

    # Ensure no direct chat/messaging routes exist anywhere in the API
    route_paths = {getattr(route, "path", "") for route in app.routes}
    assert not any("message" in p or "chat" in p for p in route_paths)

    # =========================================================================
    # WORKFLOW A: Mentor logs in, creates program, generates AI activities, gets invite code
    # =========================================================================
    mentor_login = client.post(
        "/api/auth/login",
        json={"email": "mentor@thinkbridge.demo", "password": "Mentor@123"},
    )
    assert mentor_login.status_code == 200
    mentor_token = mentor_login.json()["access_token"]
    assert mentor_login.json()["user"]["role"] == "mentor"

    prog_res = client.post(
        "/api/programs",
        headers=_headers(mentor_token),
        json={
            "title": "First-Principles Product Strategy",
            "description": "Analyze market assumptions and build testable strategies.",
            "learning_goal": "Decompose ambiguous product problems into causal hypotheses.",
            "evaluation_criteria": "Logical reasoning, Clarity, Creativity",
            "duration_days": 21,
            "difficulty_level": "intermediate",
            "status": "active",
        },
    )
    assert prog_res.status_code == 201
    program = prog_res.json()
    invite_code = program["invitation_code"]
    assert invite_code.startswith("TB-")

    gen_res = client.post(
        f"/api/mentor/programs/{program['id']}/activities/generate",
        headers=_headers(mentor_token),
        json={
            "program_title": program["title"],
            "description": program["description"],
            "learning_goal": program["learning_goal"],
            "mentor_instructions": "Focus on assumption testing.",
            "evaluation_criteria": program["evaluation_criteria"],
            "difficulty_level": "Intermediate",
            "duration_days": program["duration_days"],
            "num_activities": 2,
        },
    )
    assert gen_res.status_code == 200
    generated_activities = gen_res.json()["activities"]
    assert len(generated_activities) == 2

    save_res = client.post(
        f"/api/mentor/programs/{program['id']}/activities/save-generated",
        headers=_headers(mentor_token),
        json={"activities": generated_activities},
    )
    assert save_res.status_code == 201
    saved_activities = save_res.json()
    assert len(saved_activities) == 2

    # =========================================================================
    # WORKFLOW B: Learner logs in, joins program, views activities, submits, gets AI eval & progress
    # =========================================================================
    learner_login = client.post(
        "/api/auth/login",
        json={"email": "learner@thinkbridge.demo", "password": "Learner@123"},
    )
    assert learner_login.status_code == 200
    learner_token = learner_login.json()["access_token"]
    learner_id = learner_login.json()["user"]["id"]
    assert learner_login.json()["user"]["role"] == "learner"

    join_res = client.post(
        "/api/learner/programs/join",
        headers=_headers(learner_token),
        json={"invitation_code": invite_code},
    )
    assert join_res.status_code == 201
    assert join_res.json()["id"] == program["id"]

    acts_res = client.get("/api/learner/activities", headers=_headers(learner_token))
    assert acts_res.status_code == 200
    learner_activities = acts_res.json()
    assert len(learner_activities) == 2
    first_act_id = learner_activities[0]["id"]

    submit_res = client.post(
        f"/api/learner/activities/{first_act_id}/submit",
        headers=_headers(learner_token),
        json={
            "answer": (
                "Assumption 1: Customers churn because onboarding lacks clear milestones. "
                "For example, if we add a 3-step checklist, activation improves."
            )
        },
    )
    assert submit_res.status_code == 201
    eval_data = submit_res.json()["evaluation"]
    assert eval_data["total_score"] > 0
    assert len(eval_data["evidence"]) >= 1

    learner_analytics = client.get("/api/learner/analytics", headers=_headers(learner_token))
    assert learner_analytics.status_code == 200
    l_stats = learner_analytics.json()
    assert l_stats["has_submissions"] is True
    assert l_stats["activities_completed"] == 1
    assert l_stats["activities_remaining"] == 1

    # =========================================================================
    # WORKFLOW C: Mentor logs in again, views submissions, AI summary, and analytics
    # =========================================================================
    mentor_login_again = client.post(
        "/api/auth/login",
        json={"email": "mentor@thinkbridge.demo", "password": "Mentor@123"},
    )
    assert mentor_login_again.status_code == 200
    m_token_2 = mentor_login_again.json()["access_token"]

    # Mentor views learner submissions (read-only)
    subs_res = client.get(
        f"/api/responses?activity_id={first_act_id}",
        headers=_headers(m_token_2),
    )
    assert subs_res.status_code == 200
    assert subs_res.json()["total"] == 1

    # Mentor views AI-generated progress summary
    summary_res = client.post(
        f"/api/mentor/programs/{program['id']}/learners/{learner_id}/ai-summary",
        headers=_headers(m_token_2),
    )
    assert summary_res.status_code == 200
    assert summary_res.json()["assessments_count"] == 1
    assert summary_res.json()["improvement_trend"] == "Insufficient Data"

    # Mentor checks performance analytics
    analytics_res = client.get("/api/mentor/analytics", headers=_headers(m_token_2))
    assert analytics_res.status_code == 200
    m_stats = analytics_res.json()
    assert m_stats["total_enrolled_learners"] == 1
    assert m_stats["activity_completion_rate"] == 50.0
    assert m_stats["average_evaluation_score"] is not None
    assert len(m_stats["criteria_breakdown"]) == 3
