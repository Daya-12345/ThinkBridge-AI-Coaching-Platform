"""Pydantic schemas for AI-generated activities, evaluations, and progress summaries."""

from typing import Literal

from pydantic import BaseModel, Field, field_validator

AIDifficultyTitle = Literal["Beginner", "Intermediate", "Advanced"]
AIMode = Literal["groq", "mock"]
ProgressTrendLabel = Literal["Improving", "Stable", "Declining", "Insufficient Data"]


class GenerateActivitiesRequest(BaseModel):
    """Input payload for AI coaching activity generation."""

    program_title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(..., min_length=1)
    learning_goal: str = Field(..., min_length=1)
    mentor_instructions: str = Field(default="", max_length=4000)
    evaluation_criteria: str = Field(..., min_length=1)
    difficulty_level: str = Field(default="Intermediate")
    duration_days: int = Field(..., gt=0, le=3650)
    num_activities: int = Field(default=3, ge=1, le=10)

    @field_validator("difficulty_level")
    @classmethod
    def normalize_difficulty(cls, value: str) -> AIDifficultyTitle:
        normalized = value.strip().lower()
        mapping: dict[str, AIDifficultyTitle] = {
            "beginner": "Beginner",
            "intermediate": "Intermediate",
            "advanced": "Advanced",
        }
        if normalized not in mapping:
            raise ValueError("difficulty_level must be Beginner, Intermediate, or Advanced.")
        return mapping[normalized]


class GeneratedActivityItem(BaseModel):
    """Validated structure for a single AI-generated coaching activity."""

    title: str = Field(..., min_length=3, max_length=200)
    description: str = Field(..., min_length=5)
    problem_statement: str = Field(..., min_length=10)
    instructions: str = Field(..., min_length=10)
    expected_response_format: str = Field(..., min_length=3)
    difficulty: AIDifficultyTitle
    evaluation_criteria: list[str] = Field(..., min_length=1)


class GeneratedActivitiesPayload(BaseModel):
    """Strict JSON wrapper returned by the LLM for activity generation."""

    activities: list[GeneratedActivityItem] = Field(..., min_length=1)


class GenerateActivitiesResponse(BaseModel):
    """API response for generated activities (includes mock/demo indicator)."""

    ai_mode: AIMode
    is_demo: bool
    demo_label: str | None = None
    activities: list[GeneratedActivityItem]


class SaveGeneratedActivitiesRequest(BaseModel):
    """Payload for saving mentor-reviewed AI-generated activities to a program."""

    activities: list[GeneratedActivityItem] = Field(..., min_length=1, max_length=20)


class AIEvaluationLLMOutput(BaseModel):
    """Strict JSON structure expected from Groq for learner response evaluation."""

    reasoning_score: float = Field(..., ge=0.0, le=10.0)
    clarity_score: float = Field(..., ge=0.0, le=10.0)
    creativity_score: float = Field(..., ge=0.0, le=10.0)
    strengths: list[str] = Field(..., min_length=1)
    improvement_areas: list[str] = Field(..., min_length=1)
    evidence: list[str] = Field(..., min_length=1)
    feedback: str = Field(..., min_length=10)
    suggestions: list[str] = Field(..., min_length=1)
    recommended_next_activity: str = Field(..., min_length=3)


class AIEvaluationResult(AIEvaluationLLMOutput):
    """Validated evaluation result with server-computed arithmetic mean total_score."""

    total_score: float = Field(..., ge=0.0, le=10.0)
    ai_mode: AIMode
    is_demo: bool
    demo_label: str | None = None


class AIProgressSummaryLLMOutput(BaseModel):
    """Strict JSON structure expected from Groq for learner progress summary."""

    overall_progress: str = Field(..., min_length=5)
    strengths: list[str]
    improvement_areas: list[str]
    improvement_trend: ProgressTrendLabel
    recommended_focus: list[str] = Field(..., min_length=1)
    mentor_summary: str = Field(..., min_length=10)


class AIProgressSummaryResponse(AIProgressSummaryLLMOutput):
    """Validated AI progress summary response."""

    learner_id: int
    program_id: int
    assessments_count: int
    ai_mode: AIMode
    is_demo: bool
    demo_label: str | None = None
