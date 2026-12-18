"""CRUD and authorization services for CoachingProgram."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ForbiddenError
from app.models.enrollment import Enrollment
from app.models.program import CoachingProgram
from app.models.user import User
from app.schemas.program import CoachingProgramCreate, CoachingProgramUpdate
from app.services.common import (
    ensure_program_access,
    ensure_program_owner,
    get_or_404,
    paginate_query,
)


def create_program(
    db: Session,
    payload: CoachingProgramCreate,
    current_user: User,
) -> CoachingProgram:
    """Create a coaching program owned by the authenticated mentor."""
    if current_user.role != "mentor":
        raise ForbiddenError("Only mentors can create coaching programs.")

    if payload.mentor_id is not None and payload.mentor_id != current_user.id:
        raise ForbiddenError("Cannot create a coaching program for another mentor.")

    program = CoachingProgram(
        mentor_id=current_user.id,
        title=payload.title.strip(),
        description=payload.description.strip(),
        learning_goal=payload.learning_goal.strip(),
        evaluation_criteria=payload.evaluation_criteria.strip(),
        duration_days=payload.duration_days,
        difficulty_level=payload.difficulty_level,
        status=payload.status,
    )
    db.add(program)
    db.commit()
    db.refresh(program)
    return program


def get_program_authorized(
    db: Session,
    program_id: int,
    current_user: User,
) -> CoachingProgram:
    """Retrieve a coaching program if current_user owns it or is enrolled."""
    program = get_or_404(db, CoachingProgram, program_id, "CoachingProgram")
    ensure_program_access(db, program, current_user)
    return program


def list_programs_authorized(
    db: Session,
    current_user: User,
    skip: int = 0,
    limit: int = 20,
    mentor_id: int | None = None,
    status: str | None = None,
) -> tuple[list[CoachingProgram], int]:
    """List coaching programs scoped to the authenticated user's role."""
    if current_user.role == "mentor":
        if mentor_id is not None and mentor_id != current_user.id:
            raise ForbiddenError("Mentors can only view their own coaching programs.")
        stmt = (
            select(CoachingProgram)
            .where(CoachingProgram.mentor_id == current_user.id)
            .order_by(CoachingProgram.id.desc())
        )
    else:
        stmt = (
            select(CoachingProgram)
            .join(Enrollment, Enrollment.program_id == CoachingProgram.id)
            .where(Enrollment.learner_id == current_user.id)
            .order_by(CoachingProgram.id.desc())
        )
        if mentor_id is not None:
            stmt = stmt.where(CoachingProgram.mentor_id == mentor_id)

    if status is not None:
        stmt = stmt.where(CoachingProgram.status == status)
    return paginate_query(db, stmt, skip, limit)


def update_program_authorized(
    db: Session,
    program_id: int,
    payload: CoachingProgramUpdate,
    current_user: User,
) -> CoachingProgram:
    """Update a coaching program owned by current_user."""
    program = get_or_404(db, CoachingProgram, program_id, "CoachingProgram")
    ensure_program_owner(program, current_user)

    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        if isinstance(value, str):
            value = value.strip()
        setattr(program, field, value)
    db.commit()
    db.refresh(program)
    return program


def delete_program_authorized(
    db: Session,
    program_id: int,
    current_user: User,
) -> None:
    """Delete a coaching program owned by current_user."""
    program = get_or_404(db, CoachingProgram, program_id, "CoachingProgram")
    ensure_program_owner(program, current_user)
    db.delete(program)
    db.commit()
