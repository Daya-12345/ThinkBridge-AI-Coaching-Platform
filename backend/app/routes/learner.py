"""API routes for the Learner Dashboard."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.auth import require_learner
from app.database import get_db
from app.models.user import User
from app.schemas.learner import (
    JoinProgramRequest,
    LearnerActivityItem,
    LearnerActivityWorkspaceResponse,
    LearnerAnalyticsResponse,
    LearnerFeedbackDetail,
    LearnerHomeResponse,
    LearnerProgramSummary,
    LearnerProgressResponse,
    SubmitActivityRequest,
    SubmitActivityResponse,
)
from app.services import learner_service

router = APIRouter(prefix="/learner", tags=["learner"])


@router.get("/home", response_model=LearnerHomeResponse)
def get_learner_home(
    current_user: User = Depends(require_learner),
    db: Session = Depends(get_db),
) -> LearnerHomeResponse:
    """Return Learner Home summary, active program, recent feedback, and chart data."""
    return learner_service.get_learner_home(db, current_user)


@router.post(
    "/programs/join",
    response_model=LearnerProgramSummary,
    status_code=status.HTTP_201_CREATED,
)
def join_program(
    payload: JoinProgramRequest,
    current_user: User = Depends(require_learner),
    db: Session = Depends(get_db),
) -> LearnerProgramSummary:
    """Join an active coaching program using its invitation code."""
    return learner_service.join_program_by_code(db, payload.invitation_code, current_user)


@router.get("/activities", response_model=list[LearnerActivityItem])
def list_my_activities(
    current_user: User = Depends(require_learner),
    db: Session = Depends(get_db),
) -> list[LearnerActivityItem]:
    """List activities in sequence across the learner's enrolled programs."""
    return learner_service.list_learner_activities(db, current_user)


@router.get("/activities/{activity_id}", response_model=LearnerActivityWorkspaceResponse)
def get_activity_workspace(
    activity_id: int,
    current_user: User = Depends(require_learner),
    db: Session = Depends(get_db),
) -> LearnerActivityWorkspaceResponse:
    """Return activity instructions, existing submission, and AI evaluation."""
    return learner_service.get_learner_activity_workspace(db, activity_id, current_user)


@router.post(
    "/activities/{activity_id}/submit",
    response_model=SubmitActivityResponse,
    status_code=status.HTTP_201_CREATED,
)
def submit_activity(
    activity_id: int,
    payload: SubmitActivityRequest,
    current_user: User = Depends(require_learner),
    db: Session = Depends(get_db),
) -> SubmitActivityResponse:
    """Submit an answer and receive immediate AI evaluation feedback."""
    return learner_service.submit_activity_response(db, activity_id, payload.answer, current_user)


@router.get("/evaluations/{evaluation_id}", response_model=LearnerFeedbackDetail)
def get_evaluation_feedback(
    evaluation_id: int,
    current_user: User = Depends(require_learner),
    db: Session = Depends(get_db),
) -> LearnerFeedbackDetail:
    """Return structured AI feedback for the learner's own evaluation."""
    return learner_service.get_learner_evaluation_detail(db, evaluation_id, current_user)


@router.get("/progress", response_model=LearnerProgressResponse)
def get_my_progress(
    current_user: User = Depends(require_learner),
    db: Session = Depends(get_db),
) -> LearnerProgressResponse:
    """Return the learner's score history, completed activities, and improvement areas."""
    return learner_service.get_learner_progress(db, current_user)


@router.get("/analytics", response_model=LearnerAnalyticsResponse)
def get_my_analytics(
    current_user: User = Depends(require_learner),
    db: Session = Depends(get_db),
) -> LearnerAnalyticsResponse:
    """Return comprehensive personal analytics for the authenticated learner."""
    return learner_service.get_learner_analytics(db, current_user)
