"""ProgressRecord ORM model."""

from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Float, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.activity import Activity
    from app.models.program import CoachingProgram
    from app.models.user import User


class ProgressRecord(Base):
    """Represents a learner's score record for a specific activity in a program."""

    __tablename__ = "progress_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    learner_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    program_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("coaching_programs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    activity_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("activities.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    score: Mapped[float] = mapped_column(Float, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    learner: Mapped["User"] = relationship("User", back_populates="progress_records")
    program: Mapped["CoachingProgram"] = relationship(
        "CoachingProgram",
        back_populates="progress_records",
    )
    activity: Mapped["Activity"] = relationship("Activity", back_populates="progress_records")
