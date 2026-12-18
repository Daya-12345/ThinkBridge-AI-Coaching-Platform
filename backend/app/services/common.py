"""Shared service helpers for lookup, pagination, and authorization."""

from typing import TypeVar

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.core.exceptions import ForbiddenError, NotFoundError
from app.database import Base
from app.models.enrollment import Enrollment
from app.models.program import CoachingProgram
from app.models.user import User

ModelT = TypeVar("ModelT", bound=Base)


def get_or_404(
    db: Session,
    model: type[ModelT],
    record_id: int,
    resource_name: str,
) -> ModelT:
    """Fetch a model instance by primary key or raise NotFoundError."""
    instance = db.get(model, record_id)
    if instance is None:
        raise NotFoundError(f"{resource_name} with id {record_id} not found.")
    return instance


def paginate_query(
    db: Session,
    stmt: Select[tuple[ModelT]],
    skip: int,
    limit: int,
) -> tuple[list[ModelT], int]:
    """Execute a paginated select statement and return (items, total_count)."""
    count_stmt = select(func.count()).select_from(stmt.order_by(None).subquery())
    total = int(db.execute(count_stmt).scalar_one())
    items = list(db.execute(stmt.offset(skip).limit(limit)).scalars().all())
    return items, total


def is_learner_enrolled(db: Session, program_id: int, learner_id: int) -> bool:
    """Return True if the learner has an enrollment in the given program."""
    stmt = select(Enrollment.id).where(
        Enrollment.program_id == program_id,
        Enrollment.learner_id == learner_id,
    )
    return db.execute(stmt).scalar_one_or_none() is not None


def ensure_program_owner(program: CoachingProgram, current_user: User) -> None:
    """Ensure current_user is the mentor who owns the coaching program."""
    if current_user.role != "mentor" or program.mentor_id != current_user.id:
        raise ForbiddenError("You do not have permission to manage this coaching program.")


def ensure_program_access(db: Session, program: CoachingProgram, current_user: User) -> None:
    """Ensure current_user is either the owning mentor or an enrolled learner."""
    if current_user.role == "mentor":
        if program.mentor_id != current_user.id:
            raise ForbiddenError("You do not have access to another mentor's program.")
        return
    if not is_learner_enrolled(db, program.id, current_user.id):
        raise ForbiddenError("You are not enrolled in this coaching program.")


def ensure_mentor_has_learner(db: Session, mentor_id: int, learner_id: int) -> None:
    """Ensure the learner is enrolled in at least one program owned by mentor_id."""
    stmt = (
        select(Enrollment.id)
        .join(CoachingProgram, Enrollment.program_id == CoachingProgram.id)
        .where(
            CoachingProgram.mentor_id == mentor_id,
            Enrollment.learner_id == learner_id,
        )
        .limit(1)
    )
    if db.execute(stmt).scalar_one_or_none() is None:
        raise ForbiddenError("You can only view learners enrolled in your coaching programs.")
