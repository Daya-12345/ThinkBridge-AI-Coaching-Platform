"""Activity ORM model."""

from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.program import CoachingProgram
    from app.models.progress import ProgressRecord
    from app.models.response import Response


class Activity(Base):
    """Represents a structured learning activity within a coaching program."""

    __tablename__ = "activities"
    __table_args__ = (
        UniqueConstraint("program_id", "sequence_number", name="uq_activity_program_sequence"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    program_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("coaching_programs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    problem_statement: Mapped[str | None] = mapped_column(Text, nullable=True)
    instructions: Mapped[str] = mapped_column(Text, nullable=False)
    expected_response_format: Mapped[str | None] = mapped_column(Text, nullable=True)
    evaluation_criteria_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    activity_type: Mapped[str] = mapped_column(String(50), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(30), nullable=False)
    sequence_number: Mapped[int] = mapped_column(Integer, nullable=False)
    due_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    program: Mapped["CoachingProgram"] = relationship(
        "CoachingProgram",
        back_populates="activities",
    )
    responses: Mapped[list["Response"]] = relationship(
        "Response",
        back_populates="activity",
        cascade="all, delete-orphan",
    )
    progress_records: Mapped[list["ProgressRecord"]] = relationship(
        "ProgressRecord",
        back_populates="activity",
        cascade="all, delete-orphan",
    )
