"""User ORM model."""

from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.enrollment import Enrollment
    from app.models.program import CoachingProgram
    from app.models.progress import ProgressRecord
    from app.models.response import Response


class User(Base):
    """Represents a platform user (mentor or learner)."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    programs: Mapped[list["CoachingProgram"]] = relationship(
        "CoachingProgram",
        back_populates="mentor",
        cascade="all, delete-orphan",
    )
    enrollments: Mapped[list["Enrollment"]] = relationship(
        "Enrollment",
        back_populates="learner",
        cascade="all, delete-orphan",
    )
    responses: Mapped[list["Response"]] = relationship(
        "Response",
        back_populates="learner",
        cascade="all, delete-orphan",
    )
    progress_records: Mapped[list["ProgressRecord"]] = relationship(
        "ProgressRecord",
        back_populates="learner",
        cascade="all, delete-orphan",
    )
