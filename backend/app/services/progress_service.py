"""CRUD and authorization services for ProgressRecord."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, ForbiddenError
from app.models.activity import Activity
from app.models.evaluation import Evaluation
from app.models.program import CoachingProgram
from app.models.progress import ProgressRecord
from app.models.response import Response
from app.models.user import User
from app.schemas.ai import (
    AIProgressSummaryLLMOutput,
    AIProgressSummaryResponse,
    ProgressTrendLabel,
)
from app.schemas.progress import ProgressRecordCreate, ProgressRecordUpdate
from app.services import ai_service, prompt_service
from app.services.common import (
    ensure_program_owner,
    get_or_404,
    is_learner_enrolled,
    paginate_query,
)


def create_progress_record_authorized(
    db: Session,
    payload: ProgressRecordCreate,
    current_user: User,
) -> ProgressRecord:
    """Create a progress record for a learner's activity in current_user's program."""
    program = get_or_404(db, CoachingProgram, payload.program_id, "CoachingProgram")
    ensure_program_owner(program, current_user)

    learner = get_or_404(db, User, payload.learner_id, "Learner")
    if learner.role != "learner":
        raise BadRequestError("Progress records can only be created for users with role 'learner'.")

    activity = get_or_404(db, Activity, payload.activity_id, "Activity")
    if activity.program_id != payload.program_id:
        raise BadRequestError(
            f"Activity {payload.activity_id} does not belong to program {payload.program_id}."
        )

    record = ProgressRecord(
        learner_id=payload.learner_id,
        program_id=payload.program_id,
        activity_id=payload.activity_id,
        score=payload.score,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def get_progress_record_authorized(
    db: Session,
    record_id: int,
    current_user: User,
) -> ProgressRecord:
    """Retrieve a progress record if current_user is the learner or owning mentor."""
    record = get_or_404(db, ProgressRecord, record_id, "ProgressRecord")
    if current_user.role == "mentor":
        ensure_program_owner(record.program, current_user)
    elif record.learner_id != current_user.id:
        raise ForbiddenError("You can only view your own progress records.")
    return record


def list_progress_records_authorized(
    db: Session,
    current_user: User,
    skip: int = 0,
    limit: int = 20,
    learner_id: int | None = None,
    program_id: int | None = None,
    activity_id: int | None = None,
) -> tuple[list[ProgressRecord], int]:
    """List progress records scoped to current_user's role."""
    if current_user.role == "mentor":
        if program_id is not None:
            program = get_or_404(db, CoachingProgram, program_id, "CoachingProgram")
            ensure_program_owner(program, current_user)
        stmt = (
            select(ProgressRecord)
            .join(CoachingProgram, ProgressRecord.program_id == CoachingProgram.id)
            .where(CoachingProgram.mentor_id == current_user.id)
            .order_by(ProgressRecord.id.desc())
        )
        if learner_id is not None:
            stmt = stmt.where(ProgressRecord.learner_id == learner_id)
        if program_id is not None:
            stmt = stmt.where(ProgressRecord.program_id == program_id)
        if activity_id is not None:
            stmt = stmt.where(ProgressRecord.activity_id == activity_id)
    else:
        if learner_id is not None and learner_id != current_user.id:
            raise ForbiddenError("Learners can only view their own progress records.")
        stmt = (
            select(ProgressRecord)
            .where(ProgressRecord.learner_id == current_user.id)
            .order_by(ProgressRecord.id.desc())
        )
        if program_id is not None:
            stmt = stmt.where(ProgressRecord.program_id == program_id)
        if activity_id is not None:
            stmt = stmt.where(ProgressRecord.activity_id == activity_id)

    return paginate_query(db, stmt, skip, limit)


def update_progress_record_authorized(
    db: Session,
    record_id: int,
    payload: ProgressRecordUpdate,
    current_user: User,
) -> ProgressRecord:
    """Update a progress record's score (owning mentor only)."""
    record = get_or_404(db, ProgressRecord, record_id, "ProgressRecord")
    ensure_program_owner(record.program, current_user)
    record.score = payload.score
    db.commit()
    db.refresh(record)
    return record


def delete_progress_record_authorized(
    db: Session,
    record_id: int,
    current_user: User,
) -> None:
    """Delete a progress record (owning mentor only)."""
    record = get_or_404(db, ProgressRecord, record_id, "ProgressRecord")
    ensure_program_owner(record.program, current_user)
    db.delete(record)
    db.commit()


def _compute_factual_trend(scores: list[float]) -> ProgressTrendLabel:
    """Compute factual trend from chronological scores; never claim improvement from <2 assessments."""
    if len(scores) < 2:
        return "Insufficient Data"
    delta = scores[-1] - scores[0]
    if delta >= 0.5:
        return "Improving"
    if delta <= -0.5:
        return "Declining"
    return "Stable"


def generate_ai_progress_summary_authorized(
    db: Session,
    *,
    program_id: int,
    learner_id: int,
    current_user: User,
    groq_client=None,
) -> AIProgressSummaryResponse:
    """Analyze actual evaluation records for a learner in a program and generate an AI summary."""
    program = get_or_404(db, CoachingProgram, program_id, "CoachingProgram")
    ensure_program_owner(program, current_user)

    learner = get_or_404(db, User, learner_id, "Learner")
    if not is_learner_enrolled(db, program.id, learner.id):
        raise ForbiddenError("Learner is not enrolled in this coaching program.")

    eval_rows = db.execute(
        select(Evaluation, Response, Activity)
        .join(Response, Evaluation.response_id == Response.id)
        .join(Activity, Response.activity_id == Activity.id)
        .where(
            Activity.program_id == program.id,
            Response.learner_id == learner.id,
        )
        .order_by(Evaluation.created_at.asc(), Evaluation.id.asc())
    ).all()

    assessments_count = len(eval_rows)
    if assessments_count == 0:
        is_demo = ai_service.is_mock_mode() and groq_client is None
        return AIProgressSummaryResponse(
            learner_id=learner.id,
            program_id=program.id,
            assessments_count=0,
            overall_progress="No evaluated activity submissions exist yet for this learner.",
            strengths=[],
            improvement_areas=[],
            improvement_trend="Insufficient Data",
            recommended_focus=["Encourage completion of the first assigned activity."],
            mentor_summary=(
                "Insufficient data: this learner has not completed any evaluated activities yet."
            ),
            ai_mode="mock" if is_demo else "groq",
            is_demo=is_demo,
            demo_label="Demo AI Response" if is_demo else None,
        )

    records_payload: list[dict[str, object]] = []
    scores: list[float] = []
    all_strengths: list[str] = []
    all_improvements: list[str] = []

    for ev, _resp, act in eval_rows:
        scores.append(ev.total_score)
        if ev.strengths and ev.strengths not in all_strengths:
            all_strengths.append(ev.strengths)
        if ev.improvement_areas and ev.improvement_areas not in all_improvements:
            all_improvements.append(ev.improvement_areas)
        records_payload.append(
            {
                "activity_title": act.title,
                "reasoning_score": ev.reasoning_score,
                "clarity_score": ev.clarity_score,
                "creativity_score": ev.creativity_score,
                "total_score": ev.total_score,
                "strengths": ev.strengths,
                "improvement_areas": ev.improvement_areas,
                "feedback": ev.feedback,
            }
        )

    factual_trend = _compute_factual_trend(scores)

    if ai_service.is_mock_mode() and groq_client is None:
        avg_score = round(sum(scores) / len(scores), 2)
        if assessments_count < 2:
            overall = (
                f"[Demo AI Response] Insufficient data for a trend ({assessments_count} assessment). "
                f"Initial score: {avg_score}."
            )
            mentor_sum = (
                f"[Demo AI Response] {learner.name} has completed 1 evaluated activity "
                f"(score: {avg_score}). Additional assessments are needed before identifying a trend."
            )
        else:
            overall = (
                f"[Demo AI Response] Completed {assessments_count} evaluated activities in "
                f"'{program.title}' with an average score of {avg_score} ({factual_trend})."
            )
            mentor_sum = (
                f"[Demo AI Response] {learner.name} shows a '{factual_trend}' trajectory across "
                f"{assessments_count} assessments (avg: {avg_score})."
            )

        return AIProgressSummaryResponse(
            learner_id=learner.id,
            program_id=program.id,
            assessments_count=assessments_count,
            overall_progress=overall,
            strengths=all_strengths[:3],
            improvement_areas=all_improvements[:3],
            improvement_trend=factual_trend,
            recommended_focus=all_improvements[:2] or ["Continue to the next sequenced activity."],
            mentor_summary=mentor_sum,
            ai_mode="mock",
            is_demo=True,
            demo_label="Demo AI Response",
        )

    system_prompt, user_prompt = prompt_service.build_progress_summary_prompts(
        program_title=program.title,
        learning_goal=program.learning_goal,
        records=records_payload,
    )
    llm_summary = ai_service.call_groq_json(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        response_schema=AIProgressSummaryLLMOutput,
        temperature=0.2,
        client=groq_client,
    )

    # Enforce rule: never claim improvement from a single assessment
    resolved_trend: ProgressTrendLabel = (
        "Insufficient Data" if assessments_count < 2 else llm_summary.improvement_trend
    )

    return AIProgressSummaryResponse(
        learner_id=learner.id,
        program_id=program.id,
        assessments_count=assessments_count,
        overall_progress=llm_summary.overall_progress,
        strengths=llm_summary.strengths,
        improvement_areas=llm_summary.improvement_areas,
        improvement_trend=resolved_trend,
        recommended_focus=llm_summary.recommended_focus,
        mentor_summary=llm_summary.mentor_summary,
        ai_mode="groq",
        is_demo=False,
        demo_label=None,
    )
