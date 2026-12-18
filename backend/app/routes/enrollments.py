"""API routes for Enrollments."""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.auth import get_current_user, require_mentor
from app.core.pagination import PaginationParams, get_pagination_params
from app.database import get_db
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.enrollment import EnrollmentCreate, EnrollmentResponse, EnrollmentUpdate
from app.services import enrollment_service

router = APIRouter(prefix="/enrollments", tags=["enrollments"])


@router.post("", response_model=EnrollmentResponse, status_code=status.HTTP_201_CREATED)
def create_enrollment(
    payload: EnrollmentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EnrollmentResponse:
    """Enroll a learner in a coaching program."""
    enrollment = enrollment_service.create_enrollment_authorized(db, payload, current_user)
    return EnrollmentResponse.model_validate(enrollment)


@router.get("", response_model=PaginatedResponse[EnrollmentResponse])
def list_enrollments(
    program_id: int | None = Query(default=None, gt=0, description="Filter by program ID"),
    learner_id: int | None = Query(default=None, gt=0, description="Filter by learner ID"),
    pagination: PaginationParams = Depends(get_pagination_params),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[EnrollmentResponse]:
    """List enrollments scoped to the authenticated mentor or learner."""
    items, total = enrollment_service.list_enrollments_authorized(
        db,
        current_user=current_user,
        skip=pagination.skip,
        limit=pagination.limit,
        program_id=program_id,
        learner_id=learner_id,
    )
    return PaginatedResponse[EnrollmentResponse](
        items=[EnrollmentResponse.model_validate(item) for item in items],
        total=total,
        skip=pagination.skip,
        limit=pagination.limit,
    )


@router.get("/{enrollment_id}", response_model=EnrollmentResponse)
def get_enrollment(
    enrollment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EnrollmentResponse:
    """Retrieve a single enrollment if authorized."""
    enrollment = enrollment_service.get_enrollment_authorized(db, enrollment_id, current_user)
    return EnrollmentResponse.model_validate(enrollment)


@router.patch("/{enrollment_id}", response_model=EnrollmentResponse)
def update_enrollment(
    enrollment_id: int,
    payload: EnrollmentUpdate,
    current_user: User = Depends(require_mentor),
    db: Session = Depends(get_db),
) -> EnrollmentResponse:
    """Update enrollment status (owning mentor only)."""
    enrollment = enrollment_service.update_enrollment_authorized(
        db, enrollment_id, payload, current_user
    )
    return EnrollmentResponse.model_validate(enrollment)


@router.delete("/{enrollment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_enrollment(
    enrollment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    """Delete an enrollment (owning mentor or enrolled learner)."""
    enrollment_service.delete_enrollment_authorized(db, enrollment_id, current_user)
