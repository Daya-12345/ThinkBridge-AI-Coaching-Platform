"""Authentication, JWT, demo seeding, and RBAC authorization tests."""

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User
from app.services.auth_service import seed_demo_accounts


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


def test_registration_login_me_and_password_hashing(client: TestClient, db_session: Session) -> None:
    """Verify registration hashes password, login issues JWT, and /me returns current user."""
    raw_password = "MyStrongPassword!1"
    user, token = _register(client, "Test Mentor", "mentor1@tb.dev", raw_password, "mentor")
    assert user["email"] == "mentor1@tb.dev"
    assert "hashed_password" not in user

    # Verify password is stored hashed, never in plain text
    db_user = db_session.execute(select(User).where(User.id == user["id"])).scalar_one()
    assert db_user.hashed_password != raw_password
    assert db_user.hashed_password.startswith("$2")

    # /api/auth/me works with valid token
    me_res = client.get("/api/auth/me", headers=_headers(token))
    assert me_res.status_code == 200
    assert me_res.json()["id"] == user["id"]

    # Login succeeds with valid credentials
    login_res = client.post(
        "/api/auth/login",
        json={"email": "mentor1@tb.dev", "password": raw_password},
    )
    assert login_res.status_code == 200
    assert login_res.json()["access_token"]

    # Login fails with wrong password
    bad_login = client.post(
        "/api/auth/login",
        json={"email": "mentor1@tb.dev", "password": "WrongPassword123"},
    )
    assert bad_login.status_code == 401


def test_demo_seed_accounts_idempotent_and_login(client: TestClient, db_session: Session) -> None:
    """Verify demo mentor and learner accounts are seeded idempotently and can log in."""
    seed_demo_accounts(db_session)
    seed_demo_accounts(db_session)  # Idempotent second call

    mentor_login = client.post(
        "/api/auth/login",
        json={"email": "mentor@thinkbridge.demo", "password": "Mentor@123"},
    )
    assert mentor_login.status_code == 200
    assert mentor_login.json()["user"]["role"] == "mentor"

    learner_login = client.post(
        "/api/auth/login",
        json={"email": "learner@thinkbridge.demo", "password": "Learner@123"},
    )
    assert learner_login.status_code == 200
    assert learner_login.json()["user"]["role"] == "learner"


def test_unauthenticated_requests_rejected(client: TestClient) -> None:
    """Protected endpoints must reject missing or invalid Bearer tokens with 401."""
    for path in ("/api/auth/me", "/api/programs", "/api/enrollments", "/api/activities", "/api/responses", "/api/evaluations", "/api/progress", "/api/users"):
        assert client.get(path).status_code == 401
        assert client.get(path, headers=_headers("invalid.jwt.token")).status_code == 401


def test_rbac_and_cross_user_isolation(client: TestClient) -> None:
    """Enforce all mentor/learner RBAC rules and prevent ID-based cross-user access."""
    mentor1, m1_token = _register(client, "Mentor One", "m1@tb.dev", "Pass1234!", "mentor")
    mentor2, m2_token = _register(client, "Mentor Two", "m2@tb.dev", "Pass1234!", "mentor")
    learner1, l1_token = _register(client, "Learner One", "l1@tb.dev", "Pass1234!", "learner")
    learner2, l2_token = _register(client, "Learner Two", "l2@tb.dev", "Pass1234!", "learner")

    # Mentor 1 creates a program and activity, and enrolls Learner 1 (NOT Learner 2)
    prog1 = client.post(
        "/api/programs",
        headers=_headers(m1_token),
        json={
            "title": "M1 Program",
            "description": "Desc",
            "learning_goal": "Goal",
            "evaluation_criteria": "Criteria",
            "duration_days": 10,
            "status": "active",
        },
    ).json()

    act1 = client.post(
        "/api/activities",
        headers=_headers(m1_token),
        json={
            "program_id": prog1["id"],
            "title": "Activity 1",
            "instructions": "Think deeply.",
            "activity_type": "reflection",
            "difficulty": "beginner",
            "sequence_number": 1,
        },
    ).json()

    client.post(
        "/api/enrollments",
        headers=_headers(m1_token),
        json={"program_id": prog1["id"], "learner_id": learner1["id"]},
    )

    # Learner 1 submits a response; Mentor 1 evaluates and records progress
    resp1 = client.post(
        "/api/responses",
        headers=_headers(l1_token),
        json={"activity_id": act1["id"], "answer": "My thoughtful answer."},
    ).json()

    eval1 = client.post(
        "/api/evaluations",
        headers=_headers(m1_token),
        json={
            "response_id": resp1["id"],
            "reasoning_score": 80.0,
            "clarity_score": 85.0,
            "creativity_score": 90.0,
            "strengths": "Clear",
            "improvement_areas": "More examples",
            "feedback": "Good job",
        },
    ).json()

    rec1 = client.post(
        "/api/progress",
        headers=_headers(m1_token),
        json={
            "learner_id": learner1["id"],
            "program_id": prog1["id"],
            "activity_id": act1["id"],
            "score": 85.0,
        },
    ).json()

    # --- Rule: Learners cannot access mentor management endpoints ---
    assert client.get("/api/users", headers=_headers(l1_token)).status_code == 403
    assert client.post("/api/programs", headers=_headers(l1_token), json={"title": "X", "description": "X", "learning_goal": "X", "evaluation_criteria": "X", "duration_days": 5}).status_code == 403
    assert client.patch(f"/api/programs/{prog1['id']}", headers=_headers(l1_token), json={"title": "Hacked"}).status_code == 403
    assert client.post("/api/activities", headers=_headers(l1_token), json={"program_id": prog1["id"], "title": "X", "instructions": "X", "activity_type": "x", "difficulty": "beginner", "sequence_number": 2}).status_code == 403
    assert client.post("/api/evaluations", headers=_headers(l1_token), json={"response_id": resp1["id"], "reasoning_score": 100, "clarity_score": 100, "creativity_score": 100, "strengths": "x", "improvement_areas": "x", "feedback": "x"}).status_code == 403
    assert client.post("/api/progress", headers=_headers(l1_token), json={"learner_id": learner1["id"], "program_id": prog1["id"], "activity_id": act1["id"], "score": 100}).status_code == 403

    # --- Rule: Mentors cannot modify learner submissions ---
    assert client.post("/api/responses", headers=_headers(m1_token), json={"activity_id": act1["id"], "answer": "Mentor spoof"}).status_code == 403
    assert client.patch(f"/api/responses/{resp1['id']}", headers=_headers(m1_token), json={"answer": "Edited by mentor"}).status_code == 403
    assert client.delete(f"/api/responses/{resp1['id']}", headers=_headers(m1_token)).status_code == 403

    # --- Rule: Mentor 2 cannot access Mentor 1's programs, learners, submissions, evaluations, or progress ---
    assert client.get(f"/api/programs/{prog1['id']}", headers=_headers(m2_token)).status_code == 403
    assert client.patch(f"/api/programs/{prog1['id']}", headers=_headers(m2_token), json={"title": "Steal"}).status_code == 403
    assert client.get(f"/api/users/{learner1['id']}", headers=_headers(m2_token)).status_code == 403
    assert client.get(f"/api/responses/{resp1['id']}", headers=_headers(m2_token)).status_code == 403
    assert client.get(f"/api/evaluations/{eval1['id']}", headers=_headers(m2_token)).status_code == 403
    assert client.get(f"/api/progress/{rec1['id']}", headers=_headers(m2_token)).status_code == 403
    assert client.get("/api/users", headers=_headers(m2_token)).json()["total"] == 0

    # --- Rule: Learner 2 (unenrolled) cannot access Program 1, Activity 1, or Learner 1's private data ---
    assert client.get(f"/api/programs/{prog1['id']}", headers=_headers(l2_token)).status_code == 403
    assert client.get(f"/api/activities/{act1['id']}", headers=_headers(l2_token)).status_code == 403
    assert client.get(f"/api/responses/{resp1['id']}", headers=_headers(l2_token)).status_code == 403
    assert client.get(f"/api/evaluations/{eval1['id']}", headers=_headers(l2_token)).status_code == 403
    assert client.get(f"/api/progress/{rec1['id']}", headers=_headers(l2_token)).status_code == 403
    assert client.get(f"/api/users/{learner1['id']}", headers=_headers(l2_token)).status_code == 403
    assert client.post("/api/responses", headers=_headers(l2_token), json={"activity_id": act1["id"], "answer": "Unenrolled"}).status_code == 403

    # --- Positive scoped access for Learner 1 and Mentor 1 ---
    assert client.get(f"/api/programs/{prog1['id']}", headers=_headers(l1_token)).status_code == 200
    assert client.get(f"/api/activities/{act1['id']}", headers=_headers(l1_token)).status_code == 200
    assert client.get(f"/api/responses/{resp1['id']}", headers=_headers(l1_token)).status_code == 200
    assert client.get(f"/api/evaluations/{eval1['id']}", headers=_headers(l1_token)).status_code == 200
    assert client.get(f"/api/progress/{rec1['id']}", headers=_headers(l1_token)).status_code == 200
    assert client.get(f"/api/users/{learner1['id']}", headers=_headers(m1_token)).status_code == 200
