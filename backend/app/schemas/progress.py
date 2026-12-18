"""Pydantic schemas for ProgressRecord."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ProgressRecordCreate(BaseModel):
    """Payload for recording learner progress on an activity."""

    learner_id: int = Field(..., gt=0)
    program_id: int = Field(..., gt=0)
    activity_id: int = Field(..., gt=0)
    score: float = Field(..., ge=0.0, le=100.0)


class ProgressRecordUpdate(BaseModel):
    """Payload for updating a progress record score."""

    score: float = Field(..., ge=0.0, le=100.0)


class ProgressRecordResponse(BaseModel):
    """Serialized progress record response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    learner_id: int
    program_id: int
    activity_id: int
    score: float
    created_at: datetime
