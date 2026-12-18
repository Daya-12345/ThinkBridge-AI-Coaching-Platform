"""API routes for Users."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.auth import get_current_user, require_mentor
from app.core.pagination import PaginationParams, get_pagination_params
from app.database import get_db
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.user import UserResponse, UserUpdate
from app.services import user_service

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=PaginatedResponse[UserResponse])
def list_enrolled_learners(
    pagination: PaginationParams = Depends(get_pagination_params),
    current_user: User = Depends(require_mentor),
    db: Session = Depends(get_db),
) -> PaginatedResponse[UserResponse]:
    """List learners enrolled in the authenticated mentor's coaching programs."""
    items, total = user_service.list_enrolled_learners_for_mentor(
        db,
        mentor=current_user,
        skip=pagination.skip,
        limit=pagination.limit,
    )
    return PaginatedResponse[UserResponse](
        items=[UserResponse.model_validate(item) for item in items],
        total=total,
        skip=pagination.skip,
        limit=pagination.limit,
    )


@router.get("/{user_id}", response_model=UserResponse)
def get_user(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserResponse:
    """Retrieve a user profile if authorized (self or mentor of enrolled learner)."""
    user = user_service.get_user_authorized(db, user_id, current_user)
    return UserResponse.model_validate(user)


@router.patch("/{user_id}", response_model=UserResponse)
def update_user(
    user_id: int,
    payload: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserResponse:
    """Update the authenticated user's own profile."""
    user = user_service.update_user_authorized(db, user_id, payload, current_user)
    return UserResponse.model_validate(user)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    """Delete the authenticated user's own account."""
    user_service.delete_user_authorized(db, user_id, current_user)
