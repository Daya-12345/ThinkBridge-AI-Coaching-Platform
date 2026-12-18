"""Pydantic schemas for Response."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ResponseCreate(BaseModel):
    """Payload for submitting a learner response to an activity."""

    activity_id: int = Field(..., gt=0)
    learner_id: int | None = Field(default=None, gt=0)
    answer: str = Field(..., min_length=1)


class ResponseUpdate(BaseModel):
    """Payload for updating a learner response."""

    answer: str = Field(..., min_length=1)


class ResponseResponse(BaseModel):
    """Serialized learner response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    activity_id: int
    learner_id: int
    answer: str
    submitted_at: datetime
