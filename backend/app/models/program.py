"""CoachingProgram ORM model."""

from datetime import datetime, timezone
import secrets
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.activity import Activity
    from app.models.enrollment import Enrollment
    from app.models.progress import ProgressRecord
    from app.models.user import User


class CoachingProgram(Base):
    """Represents a mentor-authored coaching program."""

    __tablename__ = "coaching_programs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    mentor_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    learning_goal: Mapped[str] = mapped_column(Text, nullable=False)
    evaluation_criteria: Mapped[str] = mapped_column(Text, nullable=False)
    duration_days: Mapped[int] = mapped_column(Integer, nullable=False)
    difficulty_level: Mapped[str] = mapped_column(
        String(30),
        default="intermediate",
        nullable=False,
    )
    invitation_code: Mapped[str] = mapped_column(
        String(20),
        unique=True,
        index=True,
        nullable=False,
        default=lambda: f"TB-{secrets.token_hex(3).upper()}",
    )
    status: Mapped[str] = mapped_column(String(30), default="draft", nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    mentor: Mapped["User"] = relationship("User", back_populates="programs")
    enrollments: Mapped[list["Enrollment"]] = relationship(
        "Enrollment",
        back_populates="program",
        cascade="all, delete-orphan",
    )
    activities: Mapped[list["Activity"]] = relationship(
        "Activity",
        back_populates="program",
        cascade="all, delete-orphan",
        order_by="Activity.sequence_number",
    )
    progress_records: Mapped[list["ProgressRecord"]] = relationship(
        "ProgressRecord",
        back_populates="program",
        cascade="all, delete-orphan",
    )
