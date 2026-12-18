"""Pydantic schemas for Enrollment."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

EnrollmentStatus = Literal["active", "completed", "dropped"]


class EnrollmentCreate(BaseModel):
    """Payload for enrolling a learner in a program."""

    program_id: int = Field(..., gt=0)
    learner_id: int = Field(..., gt=0)
    enrollment_status: EnrollmentStatus = "active"


class EnrollmentUpdate(BaseModel):
    """Payload for updating enrollment status."""

    enrollment_status: EnrollmentStatus


class EnrollmentResponse(BaseModel):
    """Serialized enrollment response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    program_id: int
    learner_id: int
    enrollment_status: EnrollmentStatus
    joined_at: datetime
