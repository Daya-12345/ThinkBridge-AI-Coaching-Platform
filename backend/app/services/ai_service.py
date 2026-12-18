"""Groq AI client wrapper, JSON validation, retries, and mock-mode detection."""

import json
import time
from typing import TypeVar

from fastapi import status
from groq import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AuthenticationError,
    BadRequestError as GroqBadRequestError,
    Groq,
    NotFoundError as GroqNotFoundError,
    RateLimitError,
)
from pydantic import BaseModel, ValidationError

from app.core.config import get_settings
from app.core.exceptions import AppError

SchemaT = TypeVar("SchemaT", bound=BaseModel)


class AIServiceError(AppError):
    """Safe, user-facing error raised when Groq AI calls fail or return invalid output."""

    def __init__(
        self,
        detail: str,
        status_code: int = status.HTTP_502_BAD_GATEWAY,
    ) -> None:
        super().__init__(detail=detail, status_code=status_code)


def is_mock_mode() -> bool:
    """Return True when AI_PROVIDER is configured for mock/demo mode."""
    return get_settings().ai_mode == "mock"


def get_groq_client(
    api_key: str | None = None,
    timeout: float | None = None,
) -> Groq:
    """Initialize and return an official Groq SDK client."""
    settings = get_settings()
    resolved_key = (api_key if api_key is not None else settings.groq_api_key).strip()
    if not resolved_key:
        raise AIServiceError(
            "Groq API key is not configured. Set GROQ_API_KEY or switch AI_PROVIDER=mock.",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    resolved_timeout = timeout if timeout is not None else settings.groq_timeout_seconds
    return Groq(
        api_key=resolved_key,
        timeout=resolved_timeout,
        max_retries=0,  # Managed explicitly below with bounded exponential backoff
    )


def _extract_json_content(raw_content: str | None) -> dict[str, object]:
    """Parse and validate JSON object from raw LLM response text."""
    if not raw_content or not raw_content.strip():
        raise AIServiceError("AI provider returned an empty response.")

    text = raw_content.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines).strip()

    try:
        parsed = json.loads(text)
    except json.JSONDecodeError as exc:
        raise AIServiceError("AI provider returned malformed JSON output.") from exc

    if not isinstance(parsed, dict):
        raise AIServiceError("AI provider returned an unexpected JSON structure.")
    return parsed


def call_groq_json(
    *,
    system_prompt: str,
    user_prompt: str,
    response_schema: type[SchemaT],
    temperature: float = 0.3,
    client: Groq | None = None,
) -> SchemaT:
    """Send a structured JSON chat completion request to Groq with bounded retries."""
    settings = get_settings()
    groq_client = client or get_groq_client()
    max_retries = max(0, settings.groq_max_retries)

    last_error: AIServiceError | None = None

    for attempt in range(max_retries + 1):
        try:
            completion = groq_client.chat.completions.create(
                model=settings.groq_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=temperature,
                response_format={"type": "json_object"},
            )

            choices = getattr(completion, "choices", None)
            if not choices:
                raise AIServiceError("AI provider returned no completion choices.")

            message = getattr(choices[0], "message", None)
            raw_content = getattr(message, "content", None) if message else None
            parsed_json = _extract_json_content(raw_content)

            try:
                return response_schema.model_validate(parsed_json)
            except ValidationError as exc:
                raise AIServiceError(
                    "AI provider output failed schema validation."
                ) from exc

        except AuthenticationError as exc:
            # Never retry invalid credentials
            raise AIServiceError(
                "AI provider authentication failed. Please verify GROQ_API_KEY.",
                status_code=status.HTTP_502_BAD_GATEWAY,
            ) from exc

        except (GroqBadRequestError, GroqNotFoundError) as exc:
            # Never retry unsupported model or malformed request errors
            raise AIServiceError(
                "AI model request was rejected. Please verify GROQ_MODEL configuration.",
                status_code=status.HTTP_502_BAD_GATEWAY,
            ) from exc

        except RateLimitError as exc:
            last_error = AIServiceError(
                "AI service rate limit reached. Please retry in a few moments.",
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            )
            if attempt < max_retries:
                time.sleep(0.5 * (2**attempt))
                continue
            raise last_error from exc

        except APITimeoutError as exc:
            last_error = AIServiceError(
                "AI service request timed out. Please try again.",
                status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            )
            if attempt < max_retries:
                time.sleep(0.5 * (2**attempt))
                continue
            raise last_error from exc

        except APIConnectionError as exc:
            last_error = AIServiceError(
                "Unable to reach AI service due to a network error.",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
            if attempt < max_retries:
                time.sleep(0.5 * (2**attempt))
                continue
            raise last_error from exc

        except APIStatusError as exc:
            last_error = AIServiceError(
                "AI service returned an unexpected error.",
                status_code=status.HTTP_502_BAD_GATEWAY,
            )
            if exc.status_code >= 500 and attempt < max_retries:
                time.sleep(0.5 * (2**attempt))
                continue
            raise last_error from exc

    assert last_error is not None
    raise last_error
