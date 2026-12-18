"""API routes for Responses."""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.auth import get_current_user, require_learner
from app.core.pagination import PaginationParams, get_pagination_params
from app.database import get_db
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.response import ResponseCreate, ResponseResponse, ResponseUpdate
from app.services import response_service

router = APIRouter(prefix="/responses", tags=["responses"])


@router.post("", response_model=ResponseResponse, status_code=status.HTTP_201_CREATED)
def create_response(
    payload: ResponseCreate,
    current_user: User = Depends(require_learner),
    db: Session = Depends(get_db),
) -> ResponseResponse:
    """Submit a learner's response to an activity (enrolled learners only)."""
    response = response_service.create_response_authorized(db, payload, current_user)
    return ResponseResponse.model_validate(response)


@router.get("", response_model=PaginatedResponse[ResponseResponse])
def list_responses(
    activity_id: int | None = Query(default=None, gt=0, description="Filter by activity ID"),
    learner_id: int | None = Query(default=None, gt=0, description="Filter by learner ID"),
    pagination: PaginationParams = Depends(get_pagination_params),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[ResponseResponse]:
    """List responses scoped to the authenticated learner or owning mentor."""
    items, total = response_service.list_responses_authorized(
        db,
        current_user=current_user,
        skip=pagination.skip,
        limit=pagination.limit,
        activity_id=activity_id,
        learner_id=learner_id,
    )
    return PaginatedResponse[ResponseResponse](
        items=[ResponseResponse.model_validate(item) for item in items],
        total=total,
        skip=pagination.skip,
        limit=pagination.limit,
    )


@router.get("/{response_id}", response_model=ResponseResponse)
def get_response(
    response_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ResponseResponse:
    """Retrieve a single response if authorized."""
    response = response_service.get_response_authorized(db, response_id, current_user)
    return ResponseResponse.model_validate(response)


@router.patch("/{response_id}", response_model=ResponseResponse)
def update_response(
    response_id: int,
    payload: ResponseUpdate,
    current_user: User = Depends(require_learner),
    db: Session = Depends(get_db),
) -> ResponseResponse:
    """Update a learner response (owning learner only; mentors cannot modify)."""
    response = response_service.update_response_authorized(db, response_id, payload, current_user)
    return ResponseResponse.model_validate(response)


@router.delete("/{response_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_response(
    response_id: int,
    current_user: User = Depends(require_learner),
    db: Session = Depends(get_db),
) -> None:
    """Delete a learner response (owning learner only; mentors cannot delete)."""
    response_service.delete_response_authorized(db, response_id, current_user)
