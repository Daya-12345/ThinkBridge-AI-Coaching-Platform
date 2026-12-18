"""Pydantic schemas for Evaluation."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class EvaluationCreate(BaseModel):
    """Payload for creating an evaluation for a learner response."""

    response_id: int = Field(..., gt=0)
    reasoning_score: float = Field(..., ge=0.0, le=100.0)
    clarity_score: float = Field(..., ge=0.0, le=100.0)
    creativity_score: float = Field(..., ge=0.0, le=100.0)
    total_score: float | None = Field(default=None, ge=0.0, le=100.0)
    strengths: str = Field(..., min_length=1)
    improvement_areas: str = Field(..., min_length=1)
    feedback: str = Field(..., min_length=1)


class EvaluationUpdate(BaseModel):
    """Payload for updating an evaluation."""

    reasoning_score: float | None = Field(default=None, ge=0.0, le=100.0)
    clarity_score: float | None = Field(default=None, ge=0.0, le=100.0)
    creativity_score: float | None = Field(default=None, ge=0.0, le=100.0)
    total_score: float | None = Field(default=None, ge=0.0, le=100.0)
    strengths: str | None = Field(default=None, min_length=1)
    improvement_areas: str | None = Field(default=None, min_length=1)
    feedback: str | None = Field(default=None, min_length=1)


class EvaluationResponse(BaseModel):
    """Serialized evaluation response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    response_id: int
    reasoning_score: float
    clarity_score: float
    creativity_score: float
    total_score: float
    strengths: str
    improvement_areas: str
    feedback: str
    created_at: datetime
