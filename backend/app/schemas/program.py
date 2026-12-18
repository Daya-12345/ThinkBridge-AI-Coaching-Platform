"""Pydantic schemas for CoachingProgram."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ProgramStatus = Literal["draft", "active", "archived"]
ProgramDifficulty = Literal["beginner", "intermediate", "advanced"]


class CoachingProgramCreate(BaseModel):
    """Payload for creating a coaching program."""

    mentor_id: int | None = Field(default=None, gt=0)
    title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(..., min_length=1)
    learning_goal: str = Field(..., min_length=1)
    evaluation_criteria: str = Field(..., min_length=1)
    duration_days: int = Field(..., gt=0, le=3650)
    difficulty_level: ProgramDifficulty = "intermediate"
    status: ProgramStatus = "draft"


class CoachingProgramUpdate(BaseModel):
    """Payload for updating a coaching program."""

    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, min_length=1)
    learning_goal: str | None = Field(default=None, min_length=1)
    evaluation_criteria: str | None = Field(default=None, min_length=1)
    duration_days: int | None = Field(default=None, gt=0, le=3650)
    difficulty_level: ProgramDifficulty | None = None
    status: ProgramStatus | None = None


class CoachingProgramResponse(BaseModel):
    """Serialized coaching program response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    mentor_id: int
    title: str
    description: str
    learning_goal: str
    evaluation_criteria: str
    duration_days: int
    difficulty_level: ProgramDifficulty
    invitation_code: str
    status: ProgramStatus
    created_at: datetime
