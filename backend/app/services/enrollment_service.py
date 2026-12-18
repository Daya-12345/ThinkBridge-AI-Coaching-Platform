"""CRUD and authorization services for Enrollment."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, ConflictError, ForbiddenError
from app.models.enrollment import Enrollment
from app.models.program import CoachingProgram
from app.models.user import User
from app.schemas.enrollment import EnrollmentCreate, EnrollmentUpdate
from app.services.common import ensure_program_owner, get_or_404, paginate_query


def create_enrollment_authorized(
    db: Session,
    payload: EnrollmentCreate,
    current_user: User,
) -> Enrollment:
    """Enroll a learner in a coaching program with role and ownership checks."""
    program = get_or_404(db, CoachingProgram, payload.program_id, "CoachingProgram")
    learner = get_or_404(db, User, payload.learner_id, "Learner")
    if learner.role != "learner":
        raise BadRequestError("Only users with role 'learner' can enroll in coaching programs.")

    if current_user.role == "mentor":
        ensure_program_owner(program, current_user)
    elif payload.learner_id != current_user.id:
        raise ForbiddenError("Learners can only enroll themselves in a coaching program.")

    existing = db.execute(
        select(Enrollment).where(
            Enrollment.program_id == payload.program_id,
            Enrollment.learner_id == payload.learner_id,
        )
    ).scalar_one_or_none()
    if existing is not None:
        raise ConflictError(
            f"Learner {payload.learner_id} is already enrolled in program {payload.program_id}."
        )

    enrollment = Enrollment(
        program_id=payload.program_id,
        learner_id=payload.learner_id,
        enrollment_status=payload.enrollment_status,
    )
    db.add(enrollment)
    db.commit()
    db.refresh(enrollment)
    return enrollment


def get_enrollment_authorized(
    db: Session,
    enrollment_id: int,
    current_user: User,
) -> Enrollment:
    """Retrieve an enrollment if current_user is the owning mentor or the enrolled learner."""
    enrollment = get_or_404(db, Enrollment, enrollment_id, "Enrollment")
    if current_user.role == "mentor":
        ensure_program_owner(enrollment.program, current_user)
    elif enrollment.learner_id != current_user.id:
        raise ForbiddenError("You can only view your own enrollments.")
    return enrollment


def list_enrollments_authorized(
    db: Session,
    current_user: User,
    skip: int = 0,
    limit: int = 20,
    program_id: int | None = None,
    learner_id: int | None = None,
) -> tuple[list[Enrollment], int]:
    """List enrollments scoped to the authenticated user."""
    if current_user.role == "mentor":
        if program_id is not None:
            program = get_or_404(db, CoachingProgram, program_id, "CoachingProgram")
            ensure_program_owner(program, current_user)
        stmt = (
            select(Enrollment)
            .join(CoachingProgram, Enrollment.program_id == CoachingProgram.id)
            .where(CoachingProgram.mentor_id == current_user.id)
            .order_by(Enrollment.id.desc())
        )
        if program_id is not None:
            stmt = stmt.where(Enrollment.program_id == program_id)
        if learner_id is not None:
            stmt = stmt.where(Enrollment.learner_id == learner_id)
    else:
        if learner_id is not None and learner_id != current_user.id:
            raise ForbiddenError("Learners can only view their own enrollments.")
        stmt = (
            select(Enrollment)
            .where(Enrollment.learner_id == current_user.id)
            .order_by(Enrollment.id.desc())
        )
        if program_id is not None:
            stmt = stmt.where(Enrollment.program_id == program_id)

    return paginate_query(db, stmt, skip, limit)


def update_enrollment_authorized(
    db: Session,
    enrollment_id: int,
    payload: EnrollmentUpdate,
    current_user: User,
) -> Enrollment:
    """Update enrollment status (owning mentor only)."""
    enrollment = get_or_404(db, Enrollment, enrollment_id, "Enrollment")
    ensure_program_owner(enrollment.program, current_user)
    enrollment.enrollment_status = payload.enrollment_status
    db.commit()
    db.refresh(enrollment)
    return enrollment


def delete_enrollment_authorized(
    db: Session,
    enrollment_id: int,
    current_user: User,
) -> None:
    """Delete an enrollment (owning mentor or the enrolled learner)."""
    enrollment = get_or_404(db, Enrollment, enrollment_id, "Enrollment")
    if current_user.role == "mentor":
        ensure_program_owner(enrollment.program, current_user)
    elif enrollment.learner_id != current_user.id:
        raise ForbiddenError("You can only remove your own enrollment.")
    db.delete(enrollment)
    db.commit()
