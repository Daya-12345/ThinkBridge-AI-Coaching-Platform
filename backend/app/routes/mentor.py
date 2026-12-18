"""API routes for Mentor Dashboard, Program Details, and Learner Progress."""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.auth import require_mentor
from app.database import get_db
from app.models.user import User
from app.schemas.activity import ActivityResponse
from app.schemas.ai import (
    AIProgressSummaryResponse,
    GenerateActivitiesRequest,
    GenerateActivitiesResponse,
    SaveGeneratedActivitiesRequest,
)
from app.schemas.enrollment import EnrollmentResponse
from app.schemas.mentor import (
    EnrollByEmailRequest,
    LearnerProgressReportItem,
    MentorAnalyticsResponse,
    MentorDashboardResponse,
    MentorProgramDetailsResponse,
)
from app.services import (
    activity_service,
    mentor_service,
    program_service,
    progress_service,
)

router = APIRouter(prefix="/mentor", tags=["mentor"])


@router.get("/dashboard", response_model=MentorDashboardResponse)
def get_dashboard(
    current_user: User = Depends(require_mentor),
    db: Session = Depends(get_db),
) -> MentorDashboardResponse:
    """Return real-time Mentor Dashboard metrics and recent activity."""
    return mentor_service.get_mentor_dashboard(db, current_user)


@router.get("/analytics", response_model=MentorAnalyticsResponse)
def get_analytics(
    program_id: int | None = Query(default=None, gt=0, description="Optional program filter"),
    current_user: User = Depends(require_mentor),
    db: Session = Depends(get_db),
) -> MentorAnalyticsResponse:
    """Return comprehensive Mentor Analytics from actual DB records."""
    return mentor_service.get_mentor_analytics(db, current_user, program_id=program_id)


@router.get("/programs/{program_id}/details", response_model=MentorProgramDetailsResponse)
def get_program_details(
    program_id: int,
    current_user: User = Depends(require_mentor),
    db: Session = Depends(get_db),
) -> MentorProgramDetailsResponse:
    """Return program details, activities, and learner performance."""
    return mentor_service.get_mentor_program_details(db, program_id, current_user)


@router.post(
    "/programs/{program_id}/enroll",
    response_model=EnrollmentResponse,
    status_code=status.HTTP_201_CREATED,
)
def enroll_learner_by_email(
    program_id: int,
    payload: EnrollByEmailRequest,
    current_user: User = Depends(require_mentor),
    db: Session = Depends(get_db),
) -> EnrollmentResponse:
    """Enroll a learner by email into the mentor's coaching program."""
    enrollment = mentor_service.enroll_learner_by_email(
        db, program_id, payload.email, current_user
    )
    return EnrollmentResponse.model_validate(enrollment)


@router.get("/learners/progress", response_model=list[LearnerProgressReportItem])
def get_learners_progress(
    program_id: int | None = Query(default=None, gt=0, description="Filter by program ID"),
    current_user: User = Depends(require_mentor),
    db: Session = Depends(get_db),
) -> list[LearnerProgressReportItem]:
    """Return learner progress reports and AI-synthesized summaries."""
    return mentor_service.get_mentor_learners_progress(db, current_user, program_id=program_id)


@router.post(
    "/programs/{program_id}/activities/generate",
    response_model=GenerateActivitiesResponse,
)
def generate_program_activities(
    program_id: int,
    payload: GenerateActivitiesRequest,
    current_user: User = Depends(require_mentor),
    db: Session = Depends(get_db),
) -> GenerateActivitiesResponse:
    """Generate structured coaching activities using Groq AI (or mock demo mode)."""
    program_service.get_program_authorized(db, program_id, current_user)
    return activity_service.generate_activities_with_ai(payload)


@router.post(
    "/programs/{program_id}/activities/save-generated",
    response_model=list[ActivityResponse],
    status_code=status.HTTP_201_CREATED,
)
def save_generated_activities(
    program_id: int,
    payload: SaveGeneratedActivitiesRequest,
    current_user: User = Depends(require_mentor),
    db: Session = Depends(get_db),
) -> list[ActivityResponse]:
    """Persist mentor-reviewed AI-generated activities into the database."""
    saved = activity_service.save_generated_activities_authorized(
        db=db,
        program_id=program_id,
        activities=payload.activities,
        current_user=current_user,
    )
    return [ActivityResponse.model_validate(item) for item in saved]


@router.post(
    "/programs/{program_id}/learners/{learner_id}/ai-summary",
    response_model=AIProgressSummaryResponse,
)
def generate_learner_ai_summary(
    program_id: int,
    learner_id: int,
    current_user: User = Depends(require_mentor),
    db: Session = Depends(get_db),
) -> AIProgressSummaryResponse:
    """Generate an AI progress summary for a learner using actual evaluation records."""
    return progress_service.generate_ai_progress_summary_authorized(
        db=db,
        program_id=program_id,
        learner_id=learner_id,
        current_user=current_user,
    )
