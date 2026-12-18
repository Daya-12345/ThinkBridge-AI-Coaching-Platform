"""Enrollment ORM model."""

from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.program import CoachingProgram
    from app.models.user import User


class Enrollment(Base):
    """Represents a learner's enrollment in a coaching program."""

    __tablename__ = "enrollments"
    __table_args__ = (
        UniqueConstraint("program_id", "learner_id", name="uq_enrollment_program_learner"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    program_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("coaching_programs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    learner_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    enrollment_status: Mapped[str] = mapped_column(
        String(30),
        default="active",
        nullable=False,
        index=True,
    )
    joined_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    program: Mapped["CoachingProgram"] = relationship(
        "CoachingProgram",
        back_populates="enrollments",
    )
    learner: Mapped["User"] = relationship(
        "User",
        back_populates="enrollments",
    )
