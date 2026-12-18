"""CRUD and authorization services for Response."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, ForbiddenError
from app.models.activity import Activity
from app.models.program import CoachingProgram
from app.models.response import Response
from app.models.user import User
from app.schemas.response import ResponseCreate, ResponseUpdate
from app.services.common import (
    ensure_program_owner,
    get_or_404,
    is_learner_enrolled,
    paginate_query,
)


def create_response_authorized(
    db: Session,
    payload: ResponseCreate,
    current_user: User,
) -> Response:
    """Submit a learner's response to an activity in an enrolled program."""
    if current_user.role != "learner":
        raise ForbiddenError("Only learners can submit activity responses.")

    if payload.learner_id is not None and payload.learner_id != current_user.id:
        raise ForbiddenError("Cannot submit a response on behalf of another learner.")

    activity = get_or_404(db, Activity, payload.activity_id, "Activity")
    if not is_learner_enrolled(db, activity.program_id, current_user.id):
        raise ForbiddenError("You must be enrolled in the program to submit a response.")

    existing = db.execute(
        select(Response).where(
            Response.activity_id == payload.activity_id,
            Response.learner_id == current_user.id,
        )
    ).scalar_one_or_none()
    if existing is not None:
        raise ConflictError("You have already submitted a response for this activity.")

    response = Response(
        activity_id=payload.activity_id,
        learner_id=current_user.id,
        answer=payload.answer.strip(),
    )
    db.add(response)
    db.commit()
    db.refresh(response)
    return response


def get_response_authorized(
    db: Session,
    response_id: int,
    current_user: User,
) -> Response:
    """Retrieve a response if current_user is the learner or the program's mentor."""
    response = get_or_404(db, Response, response_id, "Response")
    if current_user.role == "mentor":
        ensure_program_owner(response.activity.program, current_user)
    elif response.learner_id != current_user.id:
        raise ForbiddenError("You can only view your own responses.")
    return response


def list_responses_authorized(
    db: Session,
    current_user: User,
    skip: int = 0,
    limit: int = 20,
    activity_id: int | None = None,
    learner_id: int | None = None,
) -> tuple[list[Response], int]:
    """List responses scoped to the authenticated user's role."""
    if current_user.role == "mentor":
        stmt = (
            select(Response)
            .join(Activity, Response.activity_id == Activity.id)
            .join(CoachingProgram, Activity.program_id == CoachingProgram.id)
            .where(CoachingProgram.mentor_id == current_user.id)
            .order_by(Response.id.desc())
        )
        if activity_id is not None:
            activity = get_or_404(db, Activity, activity_id, "Activity")
            ensure_program_owner(activity.program, current_user)
            stmt = stmt.where(Response.activity_id == activity_id)
        if learner_id is not None:
            stmt = stmt.where(Response.learner_id == learner_id)
    else:
        if learner_id is not None and learner_id != current_user.id:
            raise ForbiddenError("Learners can only view their own responses.")
        stmt = (
            select(Response)
            .where(Response.learner_id == current_user.id)
            .order_by(Response.id.desc())
        )
        if activity_id is not None:
            stmt = stmt.where(Response.activity_id == activity_id)

    return paginate_query(db, stmt, skip, limit)


def update_response_authorized(
    db: Session,
    response_id: int,
    payload: ResponseUpdate,
    current_user: User,
) -> Response:
    """Update a learner response (owning learner only; mentors cannot modify)."""
    if current_user.role != "learner":
        raise ForbiddenError("Mentors cannot modify learner submissions.")

    response = get_or_404(db, Response, response_id, "Response")
    if response.learner_id != current_user.id:
        raise ForbiddenError("You can only modify your own responses.")

    response.answer = payload.answer.strip()
    db.commit()
    db.refresh(response)
    return response


def delete_response_authorized(
    db: Session,
    response_id: int,
    current_user: User,
) -> None:
    """Delete a learner response (owning learner only; mentors cannot delete)."""
    if current_user.role != "learner":
        raise ForbiddenError("Mentors cannot delete learner submissions.")

    response = get_or_404(db, Response, response_id, "Response")
    if response.learner_id != current_user.id:
        raise ForbiddenError("You can only delete your own responses.")

    db.delete(response)
    db.commit()
