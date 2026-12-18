"""Senior QA security, input validation, JWT expiration, and CORS tests."""

from datetime import timedelta

import httpx
import pytest
from fastapi.testclient import TestClient
from groq import AuthenticationError

from app.core.config import get_settings
from app.core.security import create_access_token
from app.services import ai_service


def test_invalid_request_validation(client: TestClient) -> None:
    """Verify Pydantic input validation rejects malformed payloads with 422."""
    # Short password
    assert (
        client.post(
            "/api/auth/register",
            json={"name": "A", "email": "a@tb.dev", "password": "short", "role": "learner"},
        ).status_code
        == 422
    )
    # Invalid role
    assert (
        client.post(
            "/api/auth/register",
            json={"name": "A", "email": "a@tb.dev", "password": "Password123!", "role": "admin"},
        ).status_code
        == 422
    )
    # Invalid email
    assert (
        client.post(
            "/api/auth/register",
            json={"name": "A", "email": "not-an-email", "password": "Password123!", "role": "mentor"},
        ).status_code
        == 422
    )

    # Register mentor to test program duration validation
    m_res = client.post(
        "/api/auth/register",
        json={"name": "M", "email": "m_val@tb.dev", "password": "Password123!", "role": "mentor"},
    )
    token = m_res.json()["access_token"]
    assert (
        client.post(
            "/api/programs",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "title": "Bad Duration",
                "description": "Desc",
                "learning_goal": "Goal",
                "evaluation_criteria": "Criteria",
                "duration_days": 0,
            },
        ).status_code
        == 422
    )


def test_expired_and_tampered_jwt_rejected(client: TestClient) -> None:
    """Verify expired or tampered JWT tokens are rejected with 401."""
    expired_token = create_access_token(subject=1, expires_delta=timedelta(seconds=-10))
    assert (
        client.get("/api/auth/me", headers={"Authorization": f"Bearer {expired_token}"}).status_code
        == 401
    )
    assert (
        client.get("/api/auth/me", headers={"Authorization": "Bearer tampered.jwt.token"}).status_code
        == 401
    )


def test_cors_allows_configured_origin_and_blocks_unknown(client: TestClient) -> None:
    """Verify CORS allows configured frontend origin and does not allow arbitrary origins."""
    allowed = client.options(
        "/api/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert allowed.headers.get("access-control-allow-origin") == "http://localhost:5173"

    blocked = client.options(
        "/api/health",
        headers={
            "Origin": "https://evil.example.com",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert blocked.headers.get("access-control-allow-origin") is None


def test_ai_error_never_leaks_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify AIServiceError never leaks GROQ_API_KEY in its detail message."""
    secret_key = "gsk_super_secret_do_not_leak_12345"
    monkeypatch.setenv("AI_PROVIDER", "groq")
    monkeypatch.setenv("GROQ_API_KEY", secret_key)
    get_settings.cache_clear()

    fake_req = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    auth_resp = httpx.Response(401, request=fake_req)

    from unittest.mock import MagicMock
    from app.schemas.ai import AIEvaluationLLMOutput

    mock_client = MagicMock()
    mock_client.chat.completions.create.side_effect = AuthenticationError(
        f"Invalid key {secret_key}", response=auth_resp, body=None
    )

    with pytest.raises(ai_service.AIServiceError) as exc_info:
        ai_service.call_groq_json(
            system_prompt="sys",
            user_prompt="usr",
            response_schema=AIEvaluationLLMOutput,
            client=mock_client,
        )
    assert secret_key not in exc_info.value.detail
    get_settings.cache_clear()
