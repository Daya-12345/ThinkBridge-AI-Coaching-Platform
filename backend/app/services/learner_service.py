"""Service layer for Learner Dashboard, Join Program, Workspace, and AI Feedback."""

import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, ConflictError, ForbiddenError, NotFoundError
from app.models.activity import Activity
from app.models.enrollment import Enrollment
from app.models.evaluation import Evaluation
from app.models.program import CoachingProgram
from app.models.response import Response
from app.models.user import User
from app.schemas.learner import (
    LearnerActivityItem,
    LearnerActivityWorkspaceResponse,
    LearnerAnalyticsResponse,
    LearnerFeedbackDetail,
    LearnerHomeResponse,
    LearnerProgramSummary,
    LearnerProgressResponse,
    RecentFeedbackItem,
    SubmitActivityResponse,
)
from app.schemas.mentor import CriteriaAverageItem, ScoreHistoryPoint
from app.schemas.response import ResponseResponse
from app.services import evaluation_service
from app.services.common import get_or_404, is_learner_enrolled


def _derive_suggestions_and_next_step(
    db: Session,
    evaluation: Evaluation,
    activity: Activity,
) -> tuple[list[str], str]:
    """Build actionable suggestions and suggested next step for an evaluation."""
    suggestions = [
        part.strip()
        for part in evaluation.improvement_areas.split(".")
        if part.strip()
    ]
    if not suggestions:
        suggestions = [evaluation.improvement_areas]

    next_act = db.execute(
        select(Activity)
        .where(
            Activity.program_id == activity.program_id,
            Activity.sequence_number > activity.sequence_number,
        )
        .order_by(Activity.sequence_number.asc())
        .limit(1)
    ).scalar_one_or_none()

    if next_act is not None:
        next_step = f"Continue to Activity {next_act.sequence_number}: '{next_act.title}'."
    else:
        next_step = "Review your improvement areas in My Progress and revisit key concepts."
    return suggestions, next_step


def _parse_json_list(raw: str | None) -> list[str]:
    if not raw:
        return []
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, list):
            return [str(x) for x in parsed if str(x).strip()]
    except json.JSONDecodeError:
        pass
    return []


def _build_feedback_detail(
    db: Session,
    evaluation: Evaluation,
    response: Response,
    activity: Activity,
    program: CoachingProgram,
    suggestions: list[str] | None = None,
    suggested_next_step: str | None = None,
    evidence: list[str] | None = None,
) -> LearnerFeedbackDetail:
    """Serialize an Evaluation into LearnerFeedbackDetail."""
    stored_suggestions = _parse_json_list(evaluation.suggestions_json)
    stored_evidence = _parse_json_list(evaluation.evidence_json)

    if suggestions is None or suggested_next_step is None:
        derived_sugg, derived_next = _derive_suggestions_and_next_step(db, evaluation, activity)
        suggestions = suggestions or stored_suggestions or derived_sugg
        suggested_next_step = (
            suggested_next_step or evaluation.recommended_next_activity or derived_next
        )

    resolved_mode = "groq" if evaluation.ai_mode == "groq" else "mock"
    return LearnerFeedbackDetail(
        evaluation_id=evaluation.id,
        response_id=response.id,
        activity_id=activity.id,
        activity_title=activity.title,
        program_title=program.title,
        reasoning_score=evaluation.reasoning_score,
        clarity_score=evaluation.clarity_score,
        creativity_score=evaluation.creativity_score,
        total_score=evaluation.total_score,
        strengths=evaluation.strengths,
        improvement_areas=evaluation.improvement_areas,
        evidence=evidence if evidence is not None else stored_evidence,
        actionable_suggestions=suggestions,
        suggested_next_step=suggested_next_step,
        feedback=evaluation.feedback,
        submitted_answer=response.answer,
        ai_mode=resolved_mode,
        is_demo=evaluation.is_demo,
        demo_label="Demo AI Response" if evaluation.is_demo else None,
        created_at=evaluation.created_at,
    )


def join_program_by_code(
    db: Session,
    invitation_code: str,
    learner: User,
) -> LearnerProgramSummary:
    """Validate invitation code, prevent duplicate enrollment, and enroll learner."""
    normalized_code = invitation_code.strip().upper()
    program = db.execute(
        select(CoachingProgram).where(CoachingProgram.invitation_code == normalized_code)
    ).scalar_one_or_none()
    if program is None:
        raise NotFoundError(f"Invalid invitation code '{normalized_code}'.")

    if program.status != "active":
        raise BadRequestError("This coaching program is not currently accepting enrollments.")

    if is_learner_enrolled(db, program.id, learner.id):
        raise ConflictError(f"You are already enrolled in '{program.title}'.")

    enrollment = Enrollment(
        program_id=program.id,
        learner_id=learner.id,
        enrollment_status="active",
    )
    db.add(enrollment)
    db.commit()

    return LearnerProgramSummary(
        id=program.id,
        title=program.title,
        description=program.description,
        learning_goal=program.learning_goal,
        duration_days=program.duration_days,
        difficulty_level=program.difficulty_level,
    )


def list_learner_activities(db: Session, learner: User) -> list[LearnerActivityItem]:
    """Return all activities in programs the learner is enrolled in, ordered by sequence."""
    rows = db.execute(
        select(Activity, CoachingProgram)
        .join(CoachingProgram, Activity.program_id == CoachingProgram.id)
        .join(Enrollment, Enrollment.program_id == CoachingProgram.id)
        .where(Enrollment.learner_id == learner.id)
        .order_by(CoachingProgram.id.asc(), Activity.sequence_number.asc(), Activity.id.asc())
    ).all()

    responses = db.execute(
        select(Response, Evaluation)
        .outerjoin(Evaluation, Evaluation.response_id == Response.id)
        .where(Response.learner_id == learner.id)
    ).all()
    resp_map = {resp.activity_id: (resp, ev) for resp, ev in responses}

    items: list[LearnerActivityItem] = []
    for act, prog in rows:
        resp_pair = resp_map.get(act.id)
        resp = resp_pair[0] if resp_pair else None
        ev = resp_pair[1] if resp_pair else None
        items.append(
            LearnerActivityItem(
                id=act.id,
                program_id=prog.id,
                program_title=prog.title,
                title=act.title,
                instructions=act.instructions,
                activity_type=act.activity_type,
                difficulty=act.difficulty,
                sequence_number=act.sequence_number,
                due_date=act.due_date,
                is_completed=resp is not None,
                response_id=resp.id if resp else None,
                evaluation_id=ev.id if ev else None,
                score=ev.total_score if ev else None,
            )
        )
    return items


def get_learner_home(db: Session, learner: User) -> LearnerHomeResponse:
    """Return summary metrics, active program, recent feedback, and progress chart."""
    enrolled_programs = list(
        db.execute(
            select(CoachingProgram)
            .join(Enrollment, Enrollment.program_id == CoachingProgram.id)
            .where(Enrollment.learner_id == learner.id)
            .order_by(Enrollment.joined_at.desc())
        ).scalars().all()
    )

    active_prog = next((p for p in enrolled_programs if p.status == "active"), None)
    if active_prog is None and enrolled_programs:
        active_prog = enrolled_programs[0]

    active_summary = (
        LearnerProgramSummary(
            id=active_prog.id,
            title=active_prog.title,
            description=active_prog.description,
            learning_goal=active_prog.learning_goal,
            duration_days=active_prog.duration_days,
            difficulty_level=active_prog.difficulty_level,
        )
        if active_prog
        else None
    )

    activities = list_learner_activities(db, learner)
    completed_count = sum(1 for a in activities if a.is_completed)

    eval_rows = db.execute(
        select(Evaluation, Response, Activity, CoachingProgram)
        .join(Response, Evaluation.response_id == Response.id)
        .join(Activity, Response.activity_id == Activity.id)
        .join(CoachingProgram, Activity.program_id == CoachingProgram.id)
        .where(Response.learner_id == learner.id)
        .order_by(Evaluation.created_at.asc(), Evaluation.id.asc())
    ).all()

    scores = [ev.total_score for ev, _r, _a, _p in eval_rows]
    avg_score = round(sum(scores) / len(scores), 1) if scores else None

    progress_chart = [
        ScoreHistoryPoint(
            activity_id=act.id,
            activity_title=act.title,
            score=ev.total_score,
            recorded_at=ev.created_at,
        )
        for ev, _r, act, _p in eval_rows
    ]

    recent_feedback = [
        RecentFeedbackItem(
            evaluation_id=ev.id,
            activity_id=act.id,
            activity_title=act.title,
            program_title=prog.title,
            total_score=ev.total_score,
            feedback=ev.feedback,
            created_at=ev.created_at,
        )
        for ev, _r, act, prog in reversed(eval_rows[-5:])
    ]

    return LearnerHomeResponse(
        active_program=active_summary,
        enrolled_programs_count=len(enrolled_programs),
        assigned_activities_count=len(activities),
        completed_activities_count=completed_count,
        average_score=avg_score,
        recent_feedback=recent_feedback,
        progress_chart=progress_chart,
    )


def get_learner_activity_workspace(
    db: Session,
    activity_id: int,
    learner: User,
) -> LearnerActivityWorkspaceResponse:
    """Return activity details, existing response, and evaluation if already submitted."""
    activity = get_or_404(db, Activity, activity_id, "Activity")
    if not is_learner_enrolled(db, activity.program_id, learner.id):
        raise ForbiddenError("You are not enrolled in the program for this activity.")

    program = activity.program
    existing_resp = db.execute(
        select(Response).where(
            Response.activity_id == activity.id,
            Response.learner_id == learner.id,
        )
    ).scalar_one_or_none()

    existing_eval = (
        db.execute(
            select(Evaluation).where(Evaluation.response_id == existing_resp.id)
        ).scalar_one_or_none()
        if existing_resp
        else None
    )

    item = LearnerActivityItem(
        id=activity.id,
        program_id=program.id,
        program_title=program.title,
        title=activity.title,
        instructions=activity.instructions,
        activity_type=activity.activity_type,
        difficulty=activity.difficulty,
        sequence_number=activity.sequence_number,
        due_date=activity.due_date,
        is_completed=existing_resp is not None,
        response_id=existing_resp.id if existing_resp else None,
        evaluation_id=existing_eval.id if existing_eval else None,
        score=existing_eval.total_score if existing_eval else None,
    )

    return LearnerActivityWorkspaceResponse(
        activity=item,
        response=ResponseResponse.model_validate(existing_resp) if existing_resp else None,
        evaluation=(
            _build_feedback_detail(db, existing_eval, existing_resp, activity, program)
            if existing_eval and existing_resp
            else None
        ),
    )


def submit_activity_response(
    db: Session,
    activity_id: int,
    answer: str,
    learner: User,
) -> SubmitActivityResponse:
    """Submit learner answer, prevent duplicates, run AI evaluation, and record progress."""
    activity = get_or_404(db, Activity, activity_id, "Activity")
    if not is_learner_enrolled(db, activity.program_id, learner.id):
        raise ForbiddenError("You must be enrolled in this program to submit an answer.")

    existing = db.execute(
        select(Response).where(
            Response.activity_id == activity.id,
            Response.learner_id == learner.id,
        )
    ).scalar_one_or_none()
    if existing is not None:
        raise ConflictError("You have already submitted an answer for this activity.")

    program = activity.program
    next_act = db.execute(
        select(Activity)
        .where(
            Activity.program_id == program.id,
            Activity.sequence_number > activity.sequence_number,
        )
        .order_by(Activity.sequence_number.asc())
        .limit(1)
    ).scalar_one_or_none()

    response = Response(
        activity_id=activity.id,
        learner_id=learner.id,
        answer=answer.strip(),
    )
    db.add(response)
    db.flush()

    evaluation, ai_result = evaluation_service.evaluate_response_with_ai(
        db=db,
        response=response,
        activity=activity,
        program=program,
        next_activity_title=next_act.title if next_act else None,
    )
    db.refresh(response)

    feedback_detail = _build_feedback_detail(
        db=db,
        evaluation=evaluation,
        response=response,
        activity=activity,
        program=program,
        suggestions=ai_result.suggestions,
        suggested_next_step=ai_result.recommended_next_activity,
        evidence=ai_result.evidence,
    )

    return SubmitActivityResponse(
        message="Response submitted and evaluated by ThinkBridge AI.",
        response=ResponseResponse.model_validate(response),
        evaluation=feedback_detail,
    )


def get_learner_evaluation_detail(
    db: Session,
    evaluation_id: int,
    learner: User,
) -> LearnerFeedbackDetail:
    """Return full AI feedback for an evaluation belonging to the authenticated learner."""
    evaluation = get_or_404(db, Evaluation, evaluation_id, "Evaluation")
    response = evaluation.response
    if response.learner_id != learner.id:
        raise ForbiddenError("You can only view AI feedback for your own submissions.")

    activity = response.activity
    program = activity.program
    return _build_feedback_detail(db, evaluation, response, activity, program)


def get_learner_progress(db: Session, learner: User) -> LearnerProgressResponse:
    """Return the learner's score history, completed activities, and improvement areas."""
    activities = list_learner_activities(db, learner)
    completed = [a for a in activities if a.is_completed]

    eval_rows = db.execute(
        select(Evaluation, Response, Activity)
        .join(Response, Evaluation.response_id == Response.id)
        .join(Activity, Response.activity_id == Activity.id)
        .where(Response.learner_id == learner.id)
        .order_by(Evaluation.created_at.asc(), Evaluation.id.asc())
    ).all()

    score_history = [
        ScoreHistoryPoint(
            activity_id=act.id,
            activity_title=act.title,
            score=ev.total_score,
            recorded_at=ev.created_at,
        )
        for ev, _resp, act in eval_rows
    ]

    scores = [pt.score for pt in score_history]
    avg_score = round(sum(scores) / len(scores), 1) if scores else None

    improvement_areas: list[str] = []
    for ev, _resp, _act in reversed(eval_rows):
        if ev.improvement_areas and ev.improvement_areas not in improvement_areas:
            improvement_areas.append(ev.improvement_areas)

    return LearnerProgressResponse(
        completed_activities_count=len(completed),
        total_activities_count=len(activities),
        average_score=avg_score,
        score_history=score_history,
        improvement_areas=improvement_areas,
        completed_activities=completed,
    )


def get_learner_analytics(db: Session, learner: User) -> LearnerAnalyticsResponse:
    """Compute personal analytics for the authenticated learner from actual DB records."""
    activities = list_learner_activities(db, learner)
    completed = [a for a in activities if a.is_completed]
    total_count = len(activities)
    completed_count = len(completed)
    remaining_count = max(0, total_count - completed_count)
    completion_rate = round((completed_count / total_count) * 100.0, 1) if total_count > 0 else 0.0

    eval_rows = db.execute(
        select(Evaluation, Response, Activity)
        .join(Response, Evaluation.response_id == Response.id)
        .join(Activity, Response.activity_id == Activity.id)
        .where(Response.learner_id == learner.id)
        .order_by(Evaluation.created_at.asc(), Evaluation.id.asc())
    ).all()

    score_history = [
        ScoreHistoryPoint(
            activity_id=act.id,
            activity_title=act.title,
            score=ev.total_score,
            recorded_at=ev.created_at,
        )
        for ev, _resp, act in eval_rows
    ]

    scores = [pt.score for pt in score_history]
    avg_score = round(sum(scores) / len(scores), 2) if scores else None

    if len(scores) < 2:
        improvement_over_time = "Insufficient Data"
        score_delta: float | None = None
    else:
        score_delta = round(scores[-1] - scores[0], 2)
        if score_delta >= 0.5:
            improvement_over_time = "Improving"
        elif score_delta <= -0.5:
            improvement_over_time = "Declining"
        else:
            improvement_over_time = "Stable"

    criteria_performance: list[CriteriaAverageItem] = []
    if eval_rows:
        n = len(eval_rows)
        criteria_performance = [
            CriteriaAverageItem(
                criterion="Logical Reasoning",
                average_score=round(sum(ev.reasoning_score for ev, _r, _a in eval_rows) / n, 2),
            ),
            CriteriaAverageItem(
                criterion="Clarity",
                average_score=round(sum(ev.clarity_score for ev, _r, _a in eval_rows) / n, 2),
            ),
            CriteriaAverageItem(
                criterion="Creativity",
                average_score=round(sum(ev.creativity_score for ev, _r, _a in eval_rows) / n, 2),
            ),
        ]

    improvement_areas: list[str] = []
    recommendations: list[str] = []
    for ev, _resp, _act in reversed(eval_rows):
        if ev.improvement_areas and ev.improvement_areas not in improvement_areas:
            improvement_areas.append(ev.improvement_areas)
        for sug in _parse_json_list(ev.suggestions_json):
            if sug not in recommendations:
                recommendations.append(sug)
        if (
            ev.recommended_next_activity
            and ev.recommended_next_activity not in recommendations
        ):
            recommendations.append(f"Next step: {ev.recommended_next_activity}")

    return LearnerAnalyticsResponse(
        has_submissions=completed_count > 0,
        activities_completed=completed_count,
        activities_remaining=remaining_count,
        total_activities=total_count,
        completion_rate=completion_rate,
        average_score=avg_score,
        improvement_over_time=improvement_over_time,
        score_delta=score_delta,
        score_history=score_history,
        criteria_performance=criteria_performance,
        improvement_areas=improvement_areas,
        personal_recommendations=recommendations[:6],
        completed_activities=completed,
    )
