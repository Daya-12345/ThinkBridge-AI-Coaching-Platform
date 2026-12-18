"""Pydantic schemas for User."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

UserRole = Literal["mentor", "learner"]


class UserCreate(BaseModel):
    """Payload for creating a new user."""

    name: str = Field(..., min_length=1, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    role: UserRole


class UserUpdate(BaseModel):
    """Payload for updating an existing user."""

    name: str | None = Field(default=None, min_length=1, max_length=120)
    role: UserRole | None = None


class UserResponse(BaseModel):
    """Public representation of a user."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    role: UserRole
    created_at: datetime
