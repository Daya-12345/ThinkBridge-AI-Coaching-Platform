"""API routes for Activities."""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.auth import get_current_user, require_mentor
from app.core.pagination import PaginationParams, get_pagination_params
from app.database import get_db
from app.models.user import User
from app.schemas.activity import ActivityCreate, ActivityResponse, ActivityUpdate
from app.schemas.common import PaginatedResponse
from app.services import activity_service

router = APIRouter(prefix="/activities", tags=["activities"])


@router.post("", response_model=ActivityResponse, status_code=status.HTTP_201_CREATED)
def create_activity(
    payload: ActivityCreate,
    current_user: User = Depends(require_mentor),
    db: Session = Depends(get_db),
) -> ActivityResponse:
    """Create a learning activity in a coaching program (owning mentor only)."""
    activity = activity_service.create_activity_authorized(db, payload, current_user)
    return ActivityResponse.model_validate(activity)


@router.get("", response_model=PaginatedResponse[ActivityResponse])
def list_activities(
    program_id: int | None = Query(default=None, gt=0, description="Filter by program ID"),
    pagination: PaginationParams = Depends(get_pagination_params),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[ActivityResponse]:
    """List activities scoped to the authenticated user's programs."""
    items, total = activity_service.list_activities_authorized(
        db,
        current_user=current_user,
        skip=pagination.skip,
        limit=pagination.limit,
        program_id=program_id,
    )
    return PaginatedResponse[ActivityResponse](
        items=[ActivityResponse.model_validate(item) for item in items],
        total=total,
        skip=pagination.skip,
        limit=pagination.limit,
    )


@router.get("/{activity_id}", response_model=ActivityResponse)
def get_activity(
    activity_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ActivityResponse:
    """Retrieve a single activity if authorized."""
    activity = activity_service.get_activity_authorized(db, activity_id, current_user)
    return ActivityResponse.model_validate(activity)


@router.patch("/{activity_id}", response_model=ActivityResponse)
def update_activity(
    activity_id: int,
    payload: ActivityUpdate,
    current_user: User = Depends(require_mentor),
    db: Session = Depends(get_db),
) -> ActivityResponse:
    """Update an activity (owning mentor only)."""
    activity = activity_service.update_activity_authorized(db, activity_id, payload, current_user)
    return ActivityResponse.model_validate(activity)


@router.delete("/{activity_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_activity(
    activity_id: int,
    current_user: User = Depends(require_mentor),
    db: Session = Depends(get_db),
) -> None:
    """Delete an activity (owning mentor only)."""
    activity_service.delete_activity_authorized(db, activity_id, current_user)
