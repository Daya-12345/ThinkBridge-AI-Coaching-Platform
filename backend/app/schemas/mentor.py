"""Pydantic schemas for Mentor Dashboard, Program Details, and Learner Progress."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr

from app.schemas.activity import ActivityResponse
from app.schemas.program import CoachingProgramResponse

TrendLabel = Literal["improving", "steady", "needs_attention", "insufficient_data"]


class RecentActivityItem(BaseModel):
    """Recent activity feed item for the mentor dashboard."""

    event_type: Literal["submission", "enrollment", "evaluation"]
    title: str
    subtitle: str
    program_id: int
    program_title: str
    learner_name: str
    score: float | None = None
    timestamp: datetime


class ProgramProgressOverviewItem(BaseModel):
    """Per-program summary metrics for dashboard charts."""

    program_id: int
    program_title: str
    enrolled_learners: int
    completion_percentage: float
    average_score: float | None = None


class MentorDashboardResponse(BaseModel):
    """Aggregated mentor dashboard metrics."""

    total_programs: int
    active_programs: int
    total_enrolled_learners: int
    average_learner_progress: float
    average_score: float | None = None
    recent_activity: list[RecentActivityItem]
    progress_overview: list[ProgramProgressOverviewItem]


class ProgramLearnerPerformance(BaseModel):
    """Learner performance summary within a specific program."""

    learner_id: int
    learner_name: str
    learner_email: str
    enrollment_status: str
    joined_at: datetime
    activities_completed: int
    total_activities: int
    completion_percentage: float
    average_score: float | None = None


class MentorProgramDetailsResponse(BaseModel):
    """Full program details including activities and learner performance."""

    program: CoachingProgramResponse
    activities: list[ActivityResponse]
    enrolled_learners: list[ProgramLearnerPerformance]
    overall_completion_percentage: float
    average_score: float | None = None


class ScoreHistoryPoint(BaseModel):
    """Single chronological score point for a learner."""

    activity_id: int
    activity_title: str
    score: float
    recorded_at: datetime


class LearnerProgressReportItem(BaseModel):
    """Detailed learner progress and AI-synthesized summary."""

    learner_id: int
    learner_name: str
    learner_email: str
    program_id: int
    program_title: str
    activities_completed: int
    total_activities: int
    completion_percentage: float
    average_score: float | None = None
    improvement_trend: TrendLabel
    score_history: list[ScoreHistoryPoint]
    strengths: list[str]
    improvement_areas: list[str]
    ai_summary: str


class EnrollByEmailRequest(BaseModel):
    """Payload for enrolling a learner by email address."""

    email: EmailStr


class CriteriaAverageItem(BaseModel):
    """Average score for a single evaluation criterion."""

    criterion: str
    average_score: float


class MentorScorePoint(BaseModel):
    """Chronological evaluation score point across mentor's programs."""

    activity_title: str
    learner_name: str
    score: float
    recorded_at: datetime


class ProgramPerformanceSummary(BaseModel):
    """Program-level performance metrics."""

    program_id: int
    program_title: str
    enrolled_learners: int
    total_activities: int
    completion_rate: float
    average_score: float | None = None


class MentorAnalyticsResponse(BaseModel):
    """Comprehensive Mentor Analytics computed from actual DB records."""

    total_enrolled_learners: int
    activity_completion_rate: float
    average_evaluation_score: float | None = None
    criteria_breakdown: list[CriteriaAverageItem]
    score_progression: list[MentorScorePoint]
    program_performance: list[ProgramPerformanceSummary]
    learner_progress: list[LearnerProgressReportItem]
