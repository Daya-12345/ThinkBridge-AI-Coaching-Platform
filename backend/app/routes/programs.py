"""API routes for CoachingPrograms."""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.auth import get_current_user, require_mentor
from app.core.pagination import PaginationParams, get_pagination_params
from app.database import get_db
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.program import (
    CoachingProgramCreate,
    CoachingProgramResponse,
    CoachingProgramUpdate,
    ProgramStatus,
)
from app.services import program_service

router = APIRouter(prefix="/programs", tags=["programs"])


@router.post("", response_model=CoachingProgramResponse, status_code=status.HTTP_201_CREATED)
def create_program(
    payload: CoachingProgramCreate,
    current_user: User = Depends(require_mentor),
    db: Session = Depends(get_db),
) -> CoachingProgramResponse:
    """Create a new coaching program (mentors only)."""
    program = program_service.create_program(db, payload, current_user)
    return CoachingProgramResponse.model_validate(program)


@router.get("", response_model=PaginatedResponse[CoachingProgramResponse])
def list_programs(
    mentor_id: int | None = Query(default=None, gt=0, description="Filter by mentor ID"),
    program_status: ProgramStatus | None = Query(
        default=None,
        alias="status",
        description="Filter by program status",
    ),
    pagination: PaginationParams = Depends(get_pagination_params),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[CoachingProgramResponse]:
    """List coaching programs owned by the mentor or enrolled by the learner."""
    items, total = program_service.list_programs_authorized(
        db,
        current_user=current_user,
        skip=pagination.skip,
        limit=pagination.limit,
        mentor_id=mentor_id,
        status=program_status,
    )
    return PaginatedResponse[CoachingProgramResponse](
        items=[CoachingProgramResponse.model_validate(item) for item in items],
        total=total,
        skip=pagination.skip,
        limit=pagination.limit,
    )


@router.get("/{program_id}", response_model=CoachingProgramResponse)
def get_program(
    program_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CoachingProgramResponse:
    """Retrieve a single coaching program if owned or enrolled."""
    program = program_service.get_program_authorized(db, program_id, current_user)
    return CoachingProgramResponse.model_validate(program)


@router.patch("/{program_id}", response_model=CoachingProgramResponse)
def update_program(
    program_id: int,
    payload: CoachingProgramUpdate,
    current_user: User = Depends(require_mentor),
    db: Session = Depends(get_db),
) -> CoachingProgramResponse:
    """Update a coaching program (owning mentor only)."""
    program = program_service.update_program_authorized(db, program_id, payload, current_user)
    return CoachingProgramResponse.model_validate(program)


@router.delete("/{program_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_program(
    program_id: int,
    current_user: User = Depends(require_mentor),
    db: Session = Depends(get_db),
) -> None:
    """Delete a coaching program (owning mentor only)."""
    program_service.delete_program_authorized(db, program_id, current_user)
