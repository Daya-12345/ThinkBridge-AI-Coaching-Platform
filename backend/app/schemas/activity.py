"""Pydantic schemas for Activity."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ActivityDifficulty = Literal["beginner", "intermediate", "advanced"]


class ActivityCreate(BaseModel):
    """Payload for creating a learning activity."""

    program_id: int = Field(..., gt=0)
    title: str = Field(..., min_length=1, max_length=200)
    instructions: str = Field(..., min_length=1)
    activity_type: str = Field(..., min_length=1, max_length=50)
    difficulty: ActivityDifficulty
    sequence_number: int = Field(..., ge=1)
    due_date: datetime | None = None


class ActivityUpdate(BaseModel):
    """Payload for updating a learning activity."""

    title: str | None = Field(default=None, min_length=1, max_length=200)
    instructions: str | None = Field(default=None, min_length=1)
    activity_type: str | None = Field(default=None, min_length=1, max_length=50)
    difficulty: ActivityDifficulty | None = None
    sequence_number: int | None = Field(default=None, ge=1)
    due_date: datetime | None = None


class ActivityResponse(BaseModel):
    """Serialized activity response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    program_id: int
    title: str
    instructions: str
    activity_type: str
    difficulty: ActivityDifficulty
    sequence_number: int
    due_date: datetime | None = None
    created_at: datetime
