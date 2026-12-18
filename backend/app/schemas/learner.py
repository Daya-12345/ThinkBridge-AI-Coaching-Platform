"""Pydantic schemas for the Learner Dashboard."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.mentor import CriteriaAverageItem, ScoreHistoryPoint
from app.schemas.program import ProgramDifficulty
from app.schemas.response import ResponseResponse


class JoinProgramRequest(BaseModel):
    """Payload for joining a coaching program via invitation code."""

    invitation_code: str = Field(..., min_length=4, max_length=32)


class LearnerProgramSummary(BaseModel):
    """Learner-safe coaching program summary (excludes mentor-only details)."""

    id: int
    title: str
    description: str
    learning_goal: str
    duration_days: int
    difficulty_level: ProgramDifficulty


class LearnerActivityItem(BaseModel):
    """Activity item with completion and score status for the learner."""

    id: int
    program_id: int
    program_title: str
    title: str
    instructions: str
    activity_type: str
    difficulty: ProgramDifficulty
    sequence_number: int
    due_date: datetime | None = None
    is_completed: bool
    response_id: int | None = None
    evaluation_id: int | None = None
    score: float | None = None


class RecentFeedbackItem(BaseModel):
    """Recent AI evaluation summary shown on Learner Home."""

    evaluation_id: int
    activity_id: int
    activity_title: str
    program_title: str
    total_score: float
    feedback: str
    created_at: datetime


class LearnerHomeResponse(BaseModel):
    """Aggregated data for Learner Home."""

    active_program: LearnerProgramSummary | None = None
    enrolled_programs_count: int
    assigned_activities_count: int
    completed_activities_count: int
    average_score: float | None = None
    recent_feedback: list[RecentFeedbackItem]
    progress_chart: list[ScoreHistoryPoint]


class SubmitActivityRequest(BaseModel):
    """Payload for submitting an answer in the Activity Workspace."""

    answer: str = Field(..., min_length=1)


class LearnerFeedbackDetail(BaseModel):
    """Structured AI feedback displayed to the learner after submission."""

    evaluation_id: int
    response_id: int
    activity_id: int
    activity_title: str
    program_title: str
    reasoning_score: float
    clarity_score: float
    creativity_score: float
    total_score: float
    strengths: str
    improvement_areas: str
    evidence: list[str] = Field(default_factory=list)
    actionable_suggestions: list[str]
    suggested_next_step: str
    feedback: str
    submitted_answer: str
    ai_mode: Literal["groq", "mock"] = "mock"
    is_demo: bool = True
    demo_label: str | None = None
    created_at: datetime


class LearnerActivityWorkspaceResponse(BaseModel):
    """Workspace payload for a single activity."""

    activity: LearnerActivityItem
    response: ResponseResponse | None = None
    evaluation: LearnerFeedbackDetail | None = None


class SubmitActivityResponse(BaseModel):
    """Confirmation and immediate AI evaluation after activity submission."""

    message: str
    response: ResponseResponse
    evaluation: LearnerFeedbackDetail


class LearnerProgressResponse(BaseModel):
    """Learner's own progress, score history, and improvement areas."""

    completed_activities_count: int
    total_activities_count: int
    average_score: float | None = None
    score_history: list[ScoreHistoryPoint]
    improvement_areas: list[str]
    completed_activities: list[LearnerActivityItem]


class LearnerAnalyticsResponse(BaseModel):
    """Comprehensive personal analytics for the authenticated learner."""

    has_submissions: bool
    activities_completed: int
    activities_remaining: int
    total_activities: int
    completion_rate: float
    average_score: float | None = None
    improvement_over_time: str
    score_delta: float | None = None
    score_history: list[ScoreHistoryPoint]
    criteria_performance: list[CriteriaAverageItem]
    improvement_areas: list[str]
    personal_recommendations: list[str]
    completed_activities: list[LearnerActivityItem]
