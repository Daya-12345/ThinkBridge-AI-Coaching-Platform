"""CRUD and authorization services for User."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, ForbiddenError
from app.core.security import hash_password
from app.models.enrollment import Enrollment
from app.models.program import CoachingProgram
from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate
from app.services.common import ensure_mentor_has_learner, get_or_404, paginate_query


def get_user_by_email(db: Session, email: str) -> User | None:
    """Return a user by email, or None if not found."""
    stmt = select(User).where(User.email == email.lower())
    return db.execute(stmt).scalar_one_or_none()


def create_user(db: Session, payload: UserCreate) -> User:
    """Create a new user with a hashed password."""
    normalized_email = payload.email.lower()
    if get_user_by_email(db, normalized_email) is not None:
        raise ConflictError(f"User with email '{normalized_email}' already exists.")

    user = User(
        name=payload.name.strip(),
        email=normalized_email,
        hashed_password=hash_password(payload.password),
        role=payload.role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def get_user_authorized(db: Session, user_id: int, current_user: User) -> User:
    """Retrieve a user by ID if current_user is authorized to view them."""
    if user_id == current_user.id:
        return current_user

    if current_user.role != "mentor":
        raise ForbiddenError("You cannot access another user's profile.")

    target = get_or_404(db, User, user_id, "User")
    ensure_mentor_has_learner(db, current_user.id, target.id)
    return target


def list_enrolled_learners_for_mentor(
    db: Session,
    mentor: User,
    skip: int = 0,
    limit: int = 20,
) -> tuple[list[User], int]:
    """List distinct learners enrolled in any coaching program owned by mentor."""
    if mentor.role != "mentor":
        raise ForbiddenError("Only mentors can list enrolled learners.")

    stmt = (
        select(User)
        .join(Enrollment, Enrollment.learner_id == User.id)
        .join(CoachingProgram, Enrollment.program_id == CoachingProgram.id)
        .where(CoachingProgram.mentor_id == mentor.id)
        .distinct()
        .order_by(User.id.asc())
    )
    return paginate_query(db, stmt, skip, limit)


def update_user_authorized(
    db: Session,
    user_id: int,
    payload: UserUpdate,
    current_user: User,
) -> User:
    """Update mutable fields on the authenticated user's own account."""
    if user_id != current_user.id:
        raise ForbiddenError("You can only update your own account.")

    user = get_or_404(db, User, user_id, "User")
    if payload.name is not None:
        user.name = payload.name.strip()
    if payload.role is not None and payload.role != user.role:
        raise ForbiddenError("Changing user role is not permitted.")
    db.commit()
    db.refresh(user)
    return user


def delete_user_authorized(db: Session, user_id: int, current_user: User) -> None:
    """Delete the authenticated user's own account."""
    if user_id != current_user.id:
        raise ForbiddenError("You can only delete your own account.")

    user = get_or_404(db, User, user_id, "User")
    db.delete(user)
    db.commit()
