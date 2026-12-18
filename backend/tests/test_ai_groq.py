"""Unit and integration tests for Groq AI service, prompt builders, mock mode, and RBAC."""

import json
from types import SimpleNamespace
from unittest.mock import MagicMock

import httpx
import pytest
from fastapi.testclient import TestClient
from groq import AuthenticationError, RateLimitError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.activity import Activity
from app.models.enrollment import Enrollment
from app.models.program import CoachingProgram
from app.models.response import Response
from app.models.user import User
from app.schemas.ai import AIEvaluationLLMOutput, GenerateActivitiesRequest
from app.services import activity_service, ai_service, evaluation_service, progress_service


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


def _fake_completion(content: str) -> SimpleNamespace:
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=content))]
    )


def test_groq_client_initialization(monkeypatch: pytest.MonkeyPatch) -> None:
    """1. Verify Groq client initializes with key and raises safe error when key is missing."""
    monkeypatch.setenv("GROQ_API_KEY", "")
    get_settings.cache_clear()
    with pytest.raises(ai_service.AIServiceError):
        ai_service.get_groq_client()

    monkeypatch.setenv("GROQ_API_KEY", "gsk_test_dummy_key")
    get_settings.cache_clear()
    client = ai_service.get_groq_client()
    assert client.api_key == "gsk_test_dummy_key"
    get_settings.cache_clear()


def test_activity_generation_and_json_validation(monkeypatch: pytest.MonkeyPatch) -> None:
    """2 & 3. Verify Groq activity generation and strict JSON/Pydantic validation."""
    monkeypatch.setenv("AI_PROVIDER", "groq")
    monkeypatch.setenv("GROQ_API_KEY", "gsk_test_dummy_key")
    get_settings.cache_clear()

    valid_payload = json.dumps(
        {
            "activities": [
                {
                    "title": "Causal Chain Mapping",
                    "description": "Map root causes behind a system bottleneck.",
                    "problem_statement": "Identify why support tickets take 48h to resolve.",
                    "instructions": "Break the workflow into 3 stages and isolate the constraint.",
                    "expected_response_format": "Bullet list of 3 stages and 1 root cause.",
                    "difficulty": "Intermediate",
                    "evaluation_criteria": ["Logical reasoning", "Clarity", "Creativity"],
                }
            ]
        }
    )

    mock_client = MagicMock()
    mock_client.chat.completions.create.return_value = _fake_completion(valid_payload)

    req = GenerateActivitiesRequest(
        program_title="Systems Thinking",
        description="Analyze complex systems.",
        learning_goal="Find root causes.",
        mentor_instructions="Focus on practical workflows.",
        evaluation_criteria="Reasoning, Clarity, Creativity",
        difficulty_level="intermediate",
        duration_days=14,
        num_activities=1,
    )
    res = activity_service.generate_activities_with_ai(req, groq_client=mock_client)
    assert res.ai_mode == "groq"
    assert res.is_demo is False
    assert len(res.activities) == 1
    assert res.activities[0].title == "Causal Chain Mapping"

    # Malformed JSON -> AIServiceError
    mock_client.chat.completions.create.return_value = _fake_completion("{not-valid-json")
    with pytest.raises(ai_service.AIServiceError, match="malformed JSON"):
        activity_service.generate_activities_with_ai(req, groq_client=mock_client)

    get_settings.cache_clear()


def test_response_evaluation_score_validation_and_mean(
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """4, 5 & 6. Verify Groq evaluation, 0-10 score validation, and arithmetic mean calculation."""
    monkeypatch.setenv("AI_PROVIDER", "groq")
    monkeypatch.setenv("GROQ_API_KEY", "gsk_test_dummy_key")
    get_settings.cache_clear()

    mentor = User(name="M", email="m_eval@tb.dev", hashed_password="x", role="mentor")
    learner = User(name="L", email="l_eval@tb.dev", hashed_password="x", role="learner")
    db_session.add_all([mentor, learner])
    db_session.flush()

    prog = CoachingProgram(
        mentor_id=mentor.id,
        title="Reasoning",
        description="Desc",
        learning_goal="Goal",
        evaluation_criteria="Logic, Clarity, Creativity",
        duration_days=7,
        difficulty_level="intermediate",
        status="active",
    )
    db_session.add(prog)
    db_session.flush()

    act = Activity(
        program_id=prog.id,
        title="Test Act",
        instructions="Explain why.",
        activity_type="reflection",
        difficulty="intermediate",
        sequence_number=1,
    )
    db_session.add(act)
    db_session.flush()

    resp = Response(
        activity_id=act.id,
        learner_id=learner.id,
        answer="Because assumptions drive decisions, we must test them first.",
    )
    db_session.add(resp)
    db_session.flush()

    mock_client = MagicMock()
    mock_client.chat.completions.create.return_value = _fake_completion(
        json.dumps(
            {
                "reasoning_score": 8,
                "clarity_score": 7,
                "creativity_score": 9,
                "strengths": ["Identified the role of assumptions"],
                "improvement_areas": ["Add a concrete example"],
                "evidence": ["Stated 'assumptions drive decisions'"],
                "feedback": "Clear core insight; support it with an example.",
                "suggestions": ["Provide one real-world example"],
                "recommended_next_activity": "Assumption Stress Test",
            }
        )
    )

    saved_eval, ai_result = evaluation_service.evaluate_response_with_ai(
        db=db_session,
        response=resp,
        activity=act,
        program=prog,
        groq_client=mock_client,
    )
    assert ai_result.total_score == 8.0
    assert saved_eval.total_score == 8.0
    assert saved_eval.ai_mode == "groq"

    # Out-of-range score (>10) fails validation
    mock_client.chat.completions.create.return_value = _fake_completion(
        json.dumps(
            {
                "reasoning_score": 15,
                "clarity_score": 7,
                "creativity_score": 9,
                "strengths": ["S"],
                "improvement_areas": ["I"],
                "evidence": ["E"],
                "feedback": "Constructive feedback text here.",
                "suggestions": ["Sug"],
                "recommended_next_activity": "Next",
            }
        )
    )
    with pytest.raises(ai_service.AIServiceError, match="schema validation"):
        evaluation_service.evaluate_response_with_ai(
            db=db_session,
            response=resp,
            activity=act,
            program=prog,
            groq_client=mock_client,
        )

    get_settings.cache_clear()


def test_progress_summary_insufficient_data_and_mock_mode(
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """7 & 8. Verify progress summary handles insufficient data and AI_PROVIDER=mock."""
    monkeypatch.setenv("AI_PROVIDER", "mock")
    get_settings.cache_clear()

    mentor = User(name="M", email="m_prog@tb.dev", hashed_password="x", role="mentor")
    learner = User(name="L", email="l_prog@tb.dev", hashed_password="x", role="learner")
    db_session.add_all([mentor, learner])
    db_session.flush()

    prog = CoachingProgram(
        mentor_id=mentor.id,
        title="Mock Prog",
        description="Desc",
        learning_goal="Goal",
        evaluation_criteria="Criteria",
        duration_days=7,
        difficulty_level="beginner",
        status="active",
    )
    db_session.add(prog)
    db_session.flush()
    db_session.add(Enrollment(program_id=prog.id, learner_id=learner.id))
    db_session.commit()

    # 0 assessments -> Insufficient Data + Demo AI Response
    summary = progress_service.generate_ai_progress_summary_authorized(
        db=db_session,
        program_id=prog.id,
        learner_id=learner.id,
        current_user=mentor,
    )
    assert summary.ai_mode == "mock"
    assert summary.is_demo is True
    assert summary.demo_label == "Demo AI Response"
    assert summary.improvement_trend == "Insufficient Data"
    get_settings.cache_clear()


def test_invalid_api_key_and_rate_limit_handling(monkeypatch: pytest.MonkeyPatch) -> None:
    """9 & 10. Verify invalid API key is not retried and rate limits use bounded retries."""
    monkeypatch.setenv("AI_PROVIDER", "groq")
    monkeypatch.setenv("GROQ_API_KEY", "gsk_bad")
    monkeypatch.setenv("GROQ_MAX_RETRIES", "1")
    get_settings.cache_clear()

    fake_req = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    auth_resp = httpx.Response(401, request=fake_req)
    rate_resp = httpx.Response(429, request=fake_req)

    # Invalid API key -> 1 call only (no retries)
    auth_client = MagicMock()
    auth_client.chat.completions.create.side_effect = AuthenticationError(
        "Invalid API key", response=auth_resp, body=None
    )
    with pytest.raises(ai_service.AIServiceError, match="authentication failed"):
        ai_service.call_groq_json(
            system_prompt="sys",
            user_prompt="usr",
            response_schema=AIEvaluationLLMOutput,
            client=auth_client,
        )
    assert auth_client.chat.completions.create.call_count == 1

    # Rate limit -> retried up to max_retries + 1 (2 calls)
    monkeypatch.setattr(ai_service.time, "sleep", lambda _s: None)
    rate_client = MagicMock()
    rate_client.chat.completions.create.side_effect = RateLimitError(
        "Rate limit", response=rate_resp, body=None
    )
    with pytest.raises(ai_service.AIServiceError, match="rate limit"):
        ai_service.call_groq_json(
            system_prompt="sys",
            user_prompt="usr",
            response_schema=AIEvaluationLLMOutput,
            client=rate_client,
        )
    assert rate_client.chat.completions.create.call_count == 2

    get_settings.cache_clear()


def test_ai_endpoints_auth_and_ownership(client: TestClient) -> None:
    """11 & 12. Verify unauthorized access (401/403) and IDOR ownership checks on AI endpoints."""
    _m1, m1_token = _register(client, "M1", "m1_ai@tb.dev", "Pass1234!", "mentor")
    _m2, m2_token = _register(client, "M2", "m2_ai@tb.dev", "Pass1234!", "mentor")
    l1, l1_token = _register(client, "L1", "l1_ai@tb.dev", "Pass1234!", "learner")

    prog = client.post(
        "/api/programs",
        headers=_headers(m1_token),
        json={
            "title": "AI Program",
            "description": "Desc",
            "learning_goal": "Goal",
            "evaluation_criteria": "Logic, Clarity, Creativity",
            "duration_days": 10,
            "difficulty_level": "intermediate",
            "status": "active",
        },
    ).json()

    gen_payload = {
        "program_title": prog["title"],
        "description": prog["description"],
        "learning_goal": prog["learning_goal"],
        "mentor_instructions": "Focus on clarity.",
        "evaluation_criteria": prog["evaluation_criteria"],
        "difficulty_level": "Intermediate",
        "duration_days": 10,
        "num_activities": 2,
    }

    # Unauthenticated -> 401
    assert (
        client.post(f"/api/mentor/programs/{prog['id']}/activities/generate", json=gen_payload).status_code
        == 401
    )

    # Learner -> 403
    assert (
        client.post(
            f"/api/mentor/programs/{prog['id']}/activities/generate",
            headers=_headers(l1_token),
            json=gen_payload,
        ).status_code
        == 403
    )

    # Other mentor (IDOR) -> 403
    assert (
        client.post(
            f"/api/mentor/programs/{prog['id']}/activities/generate",
            headers=_headers(m2_token),
            json=gen_payload,
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/mentor/programs/{prog['id']}/learners/{l1['id']}/ai-summary",
            headers=_headers(m2_token),
        ).status_code
        == 403
    )

    # Owning mentor generates & saves in mock mode -> 200 & 201
    gen_res = client.post(
        f"/api/mentor/programs/{prog['id']}/activities/generate",
        headers=_headers(m1_token),
        json=gen_payload,
    )
    assert gen_res.status_code == 200
    gen_body = gen_res.json()
    assert gen_body["is_demo"] is True
    assert gen_body["demo_label"] == "Demo AI Response"
    assert len(gen_body["activities"]) == 2

    save_res = client.post(
        f"/api/mentor/programs/{prog['id']}/activities/save-generated",
        headers=_headers(m1_token),
        json={"activities": gen_body["activities"]},
    )
    assert save_res.status_code == 201
    assert len(save_res.json()) == 2
