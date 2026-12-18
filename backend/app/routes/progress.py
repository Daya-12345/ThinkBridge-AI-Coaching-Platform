"""API routes for ProgressRecords."""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.auth import get_current_user, require_mentor
from app.core.pagination import PaginationParams, get_pagination_params
from app.database import get_db
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.progress import (
    ProgressRecordCreate,
    ProgressRecordResponse,
    ProgressRecordUpdate,
)
from app.services import progress_service

router = APIRouter(prefix="/progress", tags=["progress"])


@router.post("", response_model=ProgressRecordResponse, status_code=status.HTTP_201_CREATED)
def create_progress_record(
    payload: ProgressRecordCreate,
    current_user: User = Depends(require_mentor),
    db: Session = Depends(get_db),
) -> ProgressRecordResponse:
    """Create a progress record for a learner activity (owning mentor only)."""
    record = progress_service.create_progress_record_authorized(db, payload, current_user)
    return ProgressRecordResponse.model_validate(record)


@router.get("", response_model=PaginatedResponse[ProgressRecordResponse])
def list_progress_records(
    learner_id: int | None = Query(default=None, gt=0, description="Filter by learner ID"),
    program_id: int | None = Query(default=None, gt=0, description="Filter by program ID"),
    activity_id: int | None = Query(default=None, gt=0, description="Filter by activity ID"),
    pagination: PaginationParams = Depends(get_pagination_params),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[ProgressRecordResponse]:
    """List progress records scoped to the authenticated learner or owning mentor."""
    items, total = progress_service.list_progress_records_authorized(
        db,
        current_user=current_user,
        skip=pagination.skip,
        limit=pagination.limit,
        learner_id=learner_id,
        program_id=program_id,
        activity_id=activity_id,
    )
    return PaginatedResponse[ProgressRecordResponse](
        items=[ProgressRecordResponse.model_validate(item) for item in items],
        total=total,
        skip=pagination.skip,
        limit=pagination.limit,
    )


@router.get("/{record_id}", response_model=ProgressRecordResponse)
def get_progress_record(
    record_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProgressRecordResponse:
    """Retrieve a single progress record if authorized."""
    record = progress_service.get_progress_record_authorized(db, record_id, current_user)
    return ProgressRecordResponse.model_validate(record)


@router.patch("/{record_id}", response_model=ProgressRecordResponse)
def update_progress_record(
    record_id: int,
    payload: ProgressRecordUpdate,
    current_user: User = Depends(require_mentor),
    db: Session = Depends(get_db),
) -> ProgressRecordResponse:
    """Update a progress record's score (owning mentor only)."""
    record = progress_service.update_progress_record_authorized(
        db, record_id, payload, current_user
    )
    return ProgressRecordResponse.model_validate(record)


@router.delete("/{record_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_progress_record(
    record_id: int,
    current_user: User = Depends(require_mentor),
    db: Session = Depends(get_db),
) -> None:
    """Delete a progress record (owning mentor only)."""
    progress_service.delete_progress_record_authorized(db, record_id, current_user)
