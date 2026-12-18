"""API routes for Evaluations."""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.auth import get_current_user, require_mentor
from app.core.pagination import PaginationParams, get_pagination_params
from app.database import get_db
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.evaluation import EvaluationCreate, EvaluationResponse, EvaluationUpdate
from app.services import evaluation_service

router = APIRouter(prefix="/evaluations", tags=["evaluations"])


@router.post("", response_model=EvaluationResponse, status_code=status.HTTP_201_CREATED)
def create_evaluation(
    payload: EvaluationCreate,
    current_user: User = Depends(require_mentor),
    db: Session = Depends(get_db),
) -> EvaluationResponse:
    """Create an evaluation for a learner response (owning mentor only)."""
    evaluation = evaluation_service.create_evaluation_authorized(db, payload, current_user)
    return EvaluationResponse.model_validate(evaluation)


@router.get("", response_model=PaginatedResponse[EvaluationResponse])
def list_evaluations(
    response_id: int | None = Query(default=None, gt=0, description="Filter by response ID"),
    pagination: PaginationParams = Depends(get_pagination_params),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[EvaluationResponse]:
    """List evaluations scoped to the authenticated learner or owning mentor."""
    items, total = evaluation_service.list_evaluations_authorized(
        db,
        current_user=current_user,
        skip=pagination.skip,
        limit=pagination.limit,
        response_id=response_id,
    )
    return PaginatedResponse[EvaluationResponse](
        items=[EvaluationResponse.model_validate(item) for item in items],
        total=total,
        skip=pagination.skip,
        limit=pagination.limit,
    )


@router.get("/{evaluation_id}", response_model=EvaluationResponse)
def get_evaluation(
    evaluation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EvaluationResponse:
    """Retrieve a single evaluation if authorized."""
    evaluation = evaluation_service.get_evaluation_authorized(db, evaluation_id, current_user)
    return EvaluationResponse.model_validate(evaluation)


@router.patch("/{evaluation_id}", response_model=EvaluationResponse)
def update_evaluation(
    evaluation_id: int,
    payload: EvaluationUpdate,
    current_user: User = Depends(require_mentor),
    db: Session = Depends(get_db),
) -> EvaluationResponse:
    """Update an evaluation (owning mentor only)."""
    evaluation = evaluation_service.update_evaluation_authorized(
        db, evaluation_id, payload, current_user
    )
    return EvaluationResponse.model_validate(evaluation)


@router.delete("/{evaluation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_evaluation(
    evaluation_id: int,
    current_user: User = Depends(require_mentor),
    db: Session = Depends(get_db),
) -> None:
    """Delete an evaluation (owning mentor only)."""
    evaluation_service.delete_evaluation_authorized(db, evaluation_id, current_user)
