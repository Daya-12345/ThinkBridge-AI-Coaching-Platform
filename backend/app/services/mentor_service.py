"""Analytics and management services for the Mentor Dashboard."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError
from app.models.activity import Activity
from app.models.enrollment import Enrollment
from app.models.evaluation import Evaluation
from app.models.program import CoachingProgram
from app.models.progress import ProgressRecord
from app.models.response import Response
from app.models.user import User
from app.schemas.activity import ActivityResponse
from app.schemas.enrollment import EnrollmentCreate
from app.schemas.mentor import (
    CriteriaAverageItem,
    LearnerProgressReportItem,
    MentorAnalyticsResponse,
    MentorDashboardResponse,
    MentorProgramDetailsResponse,
    MentorScorePoint,
    ProgramLearnerPerformance,
    ProgramPerformanceSummary,
    ProgramProgressOverviewItem,
    RecentActivityItem,
    ScoreHistoryPoint,
    TrendLabel,
)
from app.schemas.program import CoachingProgramResponse
from app.services import enrollment_service, user_service
from app.services.common import ensure_program_owner, get_or_404


def _compute_trend(scores: list[float]) -> TrendLabel:
    """Determine improvement trend from chronological scores."""
    if len(scores) < 2:
        return "insufficient_data"
    delta = scores[-1] - scores[0]
    if delta >= 5.0:
        return "improving"
    if delta <= -5.0:
        return "needs_attention"
    return "steady"


def _synthesize_ai_summary(
    learner_name: str,
    program_title: str,
    completed: int,
    total_activities: int,
    avg_score: float | None,
    trend: TrendLabel,
    strengths: list[str],
    improvement_areas: list[str],
) -> str:
    """Synthesize a concise AI intermediary progress summary for the mentor."""
    completion_pct = round((completed / total_activities) * 100.0, 1) if total_activities > 0 else 0.0
    score_part = f"an average score of {avg_score:.1f}%" if avg_score is not None else "no evaluated scores yet"
    trend_text = {
        "improving": "showing an upward performance trend",
        "steady": "maintaining steady performance",
        "needs_attention": "showing a recent dip that warrants targeted follow-up activities",
        "insufficient_data": "building an initial performance baseline",
    }[trend]

    summary = (
        f"{learner_name} has completed {completed} of {total_activities} activities "
        f"({completion_pct:.1f}%) in {program_title}, with {score_part}, and is {trend_text}."
    )
    if strengths:
        summary += f" Key strengths: {strengths[0]}"
    if improvement_areas:
        summary += f" Focus next on: {improvement_areas[0]}"
    return summary


def _get_learner_program_metrics(
    db: Session,
    program_id: int,
    learner_id: int,
    total_activities: int,
) -> tuple[int, float, float | None, list[ScoreHistoryPoint], list[str], list[str]]:
    """Compute completion, scores, strengths, and improvement areas for a learner in a program."""
    # Completed distinct activities via submitted responses
    response_rows = db.execute(
        select(Response, Activity, Evaluation)
        .join(Activity, Response.activity_id == Activity.id)
        .outerjoin(Evaluation, Evaluation.response_id == Response.id)
        .where(
            Activity.program_id == program_id,
            Response.learner_id == learner_id,
        )
        .order_by(Response.submitted_at.asc())
    ).all()

    completed_activity_ids = {row[1].id for row in response_rows}
    activities_completed = len(completed_activity_ids)
    completion_pct = (
        round((activities_completed / total_activities) * 100.0, 1)
        if total_activities > 0
        else 0.0
    )

    # Progress records (chronological)
    progress_rows = db.execute(
        select(ProgressRecord, Activity)
        .join(Activity, ProgressRecord.activity_id == Activity.id)
        .where(
            ProgressRecord.program_id == program_id,
            ProgressRecord.learner_id == learner_id,
        )
        .order_by(ProgressRecord.created_at.asc(), ProgressRecord.id.asc())
    ).all()

    score_history: list[ScoreHistoryPoint] = [
        ScoreHistoryPoint(
            activity_id=act.id,
            activity_title=act.title,
            score=rec.score,
            recorded_at=rec.created_at,
        )
        for rec, act in progress_rows
    ]

    # Fallback to evaluation scores if no explicit ProgressRecords exist
    if not score_history:
        for resp, act, ev in response_rows:
            if ev is not None:
                score_history.append(
                    ScoreHistoryPoint(
                        activity_id=act.id,
                        activity_title=act.title,
                        score=ev.total_score,
                        recorded_at=ev.created_at,
                    )
                )

    scores = [pt.score for pt in score_history]
    avg_score = round(sum(scores) / len(scores), 1) if scores else None

    strengths: list[str] = []
    improvement_areas: list[str] = []
    for _resp, _act, ev in response_rows:
        if ev is not None:
            if ev.strengths and ev.strengths not in strengths:
                strengths.append(ev.strengths)
            if ev.improvement_areas and ev.improvement_areas not in improvement_areas:
                improvement_areas.append(ev.improvement_areas)

    return (
        activities_completed,
        completion_pct,
        avg_score,
        score_history,
        strengths,
        improvement_areas,
    )


def get_mentor_dashboard(db: Session, mentor: User) -> MentorDashboardResponse:
    """Compute real-time Mentor Dashboard metrics from the database."""
    programs = list(
        db.execute(
            select(CoachingProgram)
            .where(CoachingProgram.mentor_id == mentor.id)
            .order_by(CoachingProgram.created_at.desc())
        ).scalars().all()
    )

    total_programs = len(programs)
    active_programs = sum(1 for p in programs if p.status == "active")

    enrollments = list(
        db.execute(
            select(Enrollment)
            .join(CoachingProgram, Enrollment.program_id == CoachingProgram.id)
            .where(CoachingProgram.mentor_id == mentor.id)
        ).scalars().all()
    )
    distinct_learner_ids = {e.learner_id for e in enrollments}
    total_enrolled_learners = len(distinct_learner_ids)

    progress_overview: list[ProgramProgressOverviewItem] = []
    all_completion_pcts: list[float] = []
    all_scores: list[float] = []

    for program in programs:
        prog_activities = list(
            db.execute(
                select(Activity).where(Activity.program_id == program.id)
            ).scalars().all()
        )
        total_acts = len(prog_activities)
        prog_enrollments = [e for e in enrollments if e.program_id == program.id]

        prog_completions: list[float] = []
        prog_scores: list[float] = []

        for enr in prog_enrollments:
            _comp, comp_pct, avg_sc, _hist, _str, _imp = _get_learner_program_metrics(
                db, program.id, enr.learner_id, total_acts
            )
            prog_completions.append(comp_pct)
            all_completion_pcts.append(comp_pct)
            if avg_sc is not None:
                prog_scores.append(avg_sc)
                all_scores.append(avg_sc)

        prog_avg_completion = (
            round(sum(prog_completions) / len(prog_completions), 1)
            if prog_completions
            else 0.0
        )
        prog_avg_score = round(sum(prog_scores) / len(prog_scores), 1) if prog_scores else None

        progress_overview.append(
            ProgramProgressOverviewItem(
                program_id=program.id,
                program_title=program.title,
                enrolled_learners=len(prog_enrollments),
                completion_percentage=prog_avg_completion,
                average_score=prog_avg_score,
            )
        )

    avg_learner_progress = (
        round(sum(all_completion_pcts) / len(all_completion_pcts), 1)
        if all_completion_pcts
        else 0.0
    )
    overall_avg_score = round(sum(all_scores) / len(all_scores), 1) if all_scores else None

    # Recent activity feed (latest 10 submissions & enrollments)
    recent_items: list[RecentActivityItem] = []

    recent_responses = db.execute(
        select(Response, Activity, CoachingProgram, User, Evaluation)
        .join(Activity, Response.activity_id == Activity.id)
        .join(CoachingProgram, Activity.program_id == CoachingProgram.id)
        .join(User, Response.learner_id == User.id)
        .outerjoin(Evaluation, Evaluation.response_id == Response.id)
        .where(CoachingProgram.mentor_id == mentor.id)
        .order_by(Response.submitted_at.desc())
        .limit(8)
    ).all()

    for resp, act, prog, learner, ev in recent_responses:
        recent_items.append(
            RecentActivityItem(
                event_type="evaluation" if ev is not None else "submission",
                title=f"{learner.name} submitted {act.title}",
                subtitle=f"AI evaluated ({ev.total_score:.1f}%)" if ev is not None else "Awaiting evaluation",
                program_id=prog.id,
                program_title=prog.title,
                learner_name=learner.name,
                score=ev.total_score if ev is not None else None,
                timestamp=resp.submitted_at,
            )
        )

    recent_enrollments = db.execute(
        select(Enrollment, CoachingProgram, User)
        .join(CoachingProgram, Enrollment.program_id == CoachingProgram.id)
        .join(User, Enrollment.learner_id == User.id)
        .where(CoachingProgram.mentor_id == mentor.id)
        .order_by(Enrollment.joined_at.desc())
        .limit(5)
    ).all()

    for enr, prog, learner in recent_enrollments:
        recent_items.append(
            RecentActivityItem(
                event_type="enrollment",
                title=f"{learner.name} joined {prog.title}",
                subtitle=f"Enrollment status: {enr.enrollment_status}",
                program_id=prog.id,
                program_title=prog.title,
                learner_name=learner.name,
                score=None,
                timestamp=enr.joined_at,
            )
        )

    recent_items.sort(key=lambda item: item.timestamp, reverse=True)

    return MentorDashboardResponse(
        total_programs=total_programs,
        active_programs=active_programs,
        total_enrolled_learners=total_enrolled_learners,
        average_learner_progress=avg_learner_progress,
        average_score=overall_avg_score,
        recent_activity=recent_items[:10],
        progress_overview=progress_overview,
    )


def get_mentor_program_details(
    db: Session,
    program_id: int,
    mentor: User,
) -> MentorProgramDetailsResponse:
    """Return full program info, activities, and per-learner performance."""
    program = get_or_404(db, CoachingProgram, program_id, "CoachingProgram")
    ensure_program_owner(program, mentor)

    activities = list(
        db.execute(
            select(Activity)
            .where(Activity.program_id == program.id)
            .order_by(Activity.sequence_number.asc(), Activity.id.asc())
        ).scalars().all()
    )
    total_acts = len(activities)

    enrollment_rows = db.execute(
        select(Enrollment, User)
        .join(User, Enrollment.learner_id == User.id)
        .where(Enrollment.program_id == program.id)
        .order_by(Enrollment.joined_at.desc())
    ).all()

    learner_performances: list[ProgramLearnerPerformance] = []
    completions: list[float] = []
    scores: list[float] = []

    for enr, learner in enrollment_rows:
        comp, comp_pct, avg_sc, _hist, _str, _imp = _get_learner_program_metrics(
            db, program.id, learner.id, total_acts
        )
        completions.append(comp_pct)
        if avg_sc is not None:
            scores.append(avg_sc)

        learner_performances.append(
            ProgramLearnerPerformance(
                learner_id=learner.id,
                learner_name=learner.name,
                learner_email=learner.email,
                enrollment_status=enr.enrollment_status,
                joined_at=enr.joined_at,
                activities_completed=comp,
                total_activities=total_acts,
                completion_percentage=comp_pct,
                average_score=avg_sc,
            )
        )

    overall_completion = round(sum(completions) / len(completions), 1) if completions else 0.0
    overall_avg_score = round(sum(scores) / len(scores), 1) if scores else None

    return MentorProgramDetailsResponse(
        program=CoachingProgramResponse.model_validate(program),
        activities=[ActivityResponse.model_validate(a) for a in activities],
        enrolled_learners=learner_performances,
        overall_completion_percentage=overall_completion,
        average_score=overall_avg_score,
    )


def get_mentor_learners_progress(
    db: Session,
    mentor: User,
    program_id: int | None = None,
) -> list[LearnerProgressReportItem]:
    """Return detailed learner progress and AI-synthesized summaries for mentor's learners."""
    if program_id is not None:
        program = get_or_404(db, CoachingProgram, program_id, "CoachingProgram")
        ensure_program_owner(program, mentor)

    stmt = (
        select(Enrollment, User, CoachingProgram)
        .join(User, Enrollment.learner_id == User.id)
        .join(CoachingProgram, Enrollment.program_id == CoachingProgram.id)
        .where(CoachingProgram.mentor_id == mentor.id)
        .order_by(CoachingProgram.id.desc(), User.name.asc())
    )
    if program_id is not None:
        stmt = stmt.where(CoachingProgram.id == program_id)

    rows = db.execute(stmt).all()
    reports: list[LearnerProgressReportItem] = []

    for _enr, learner, prog in rows:
        total_acts = len(
            db.execute(select(Activity.id).where(Activity.program_id == prog.id)).scalars().all()
        )
        comp, comp_pct, avg_sc, history, strengths, improvements = _get_learner_program_metrics(
            db, prog.id, learner.id, total_acts
        )
        trend = _compute_trend([pt.score for pt in history])
        ai_summary = _synthesize_ai_summary(
            learner_name=learner.name,
            program_title=prog.title,
            completed=comp,
            total_activities=total_acts,
            avg_score=avg_sc,
            trend=trend,
            strengths=strengths,
            improvement_areas=improvements,
        )
        reports.append(
            LearnerProgressReportItem(
                learner_id=learner.id,
                learner_name=learner.name,
                learner_email=learner.email,
                program_id=prog.id,
                program_title=prog.title,
                activities_completed=comp,
                total_activities=total_acts,
                completion_percentage=comp_pct,
                average_score=avg_sc,
                improvement_trend=trend,
                score_history=history,
                strengths=strengths,
                improvement_areas=improvements,
                ai_summary=ai_summary,
            )
        )

    return reports


def enroll_learner_by_email(
    db: Session,
    program_id: int,
    email: str,
    mentor: User,
) -> Enrollment:
    """Enroll a learner into mentor's program using their email address."""
    learner = user_service.get_user_by_email(db, email)
    if learner is None:
        raise BadRequestError(f"No user found with email '{email}'.")
    return enrollment_service.create_enrollment_authorized(
        db,
        EnrollmentCreate(program_id=program_id, learner_id=learner.id),
        mentor,
    )


def get_mentor_analytics(
    db: Session,
    mentor: User,
    program_id: int | None = None,
) -> MentorAnalyticsResponse:
    """Compute comprehensive mentor analytics strictly from actual DB records."""
    if program_id is not None:
        target_prog = get_or_404(db, CoachingProgram, program_id, "CoachingProgram")
        ensure_program_owner(target_prog, mentor)

    prog_stmt = select(CoachingProgram).where(CoachingProgram.mentor_id == mentor.id)
    if program_id is not None:
        prog_stmt = prog_stmt.where(CoachingProgram.id == program_id)
    programs = list(db.execute(prog_stmt.order_by(CoachingProgram.id.desc())).scalars().all())

    learner_reports = get_mentor_learners_progress(db, mentor, program_id=program_id)
    distinct_learners = {r.learner_id for r in learner_reports}

    # Program-level performance & overall completion rate
    program_performance: list[ProgramPerformanceSummary] = []
    all_completion_rates: list[float] = []

    for prog in programs:
        total_acts = len(
            db.execute(select(Activity.id).where(Activity.program_id == prog.id)).scalars().all()
        )
        prog_reports = [r for r in learner_reports if r.program_id == prog.id]
        prog_completions = [r.completion_percentage for r in prog_reports]
        prog_scores = [r.average_score for r in prog_reports if r.average_score is not None]

        all_completion_rates.extend(prog_completions)
        program_performance.append(
            ProgramPerformanceSummary(
                program_id=prog.id,
                program_title=prog.title,
                enrolled_learners=len(prog_reports),
                total_activities=total_acts,
                completion_rate=(
                    round(sum(prog_completions) / len(prog_completions), 1)
                    if prog_completions
                    else 0.0
                ),
                average_score=(
                    round(sum(prog_scores) / len(prog_scores), 2) if prog_scores else None
                ),
            )
        )

    activity_completion_rate = (
        round(sum(all_completion_rates) / len(all_completion_rates), 1)
        if all_completion_rates
        else 0.0
    )

    # Criteria averages & chronological score progression from actual evaluations
    eval_stmt = (
        select(Evaluation, Activity, User)
        .join(Response, Evaluation.response_id == Response.id)
        .join(Activity, Response.activity_id == Activity.id)
        .join(CoachingProgram, Activity.program_id == CoachingProgram.id)
        .join(User, Response.learner_id == User.id)
        .where(CoachingProgram.mentor_id == mentor.id)
        .order_by(Evaluation.created_at.asc(), Evaluation.id.asc())
    )
    if program_id is not None:
        eval_stmt = eval_stmt.where(CoachingProgram.id == program_id)

    eval_rows = db.execute(eval_stmt).all()

    criteria_breakdown: list[CriteriaAverageItem] = []
    score_progression: list[MentorScorePoint] = []
    avg_eval_score: float | None = None

    if eval_rows:
        n = len(eval_rows)
        avg_reasoning = round(sum(ev.reasoning_score for ev, _a, _u in eval_rows) / n, 2)
        avg_clarity = round(sum(ev.clarity_score for ev, _a, _u in eval_rows) / n, 2)
        avg_creativity = round(sum(ev.creativity_score for ev, _a, _u in eval_rows) / n, 2)
        avg_eval_score = round(sum(ev.total_score for ev, _a, _u in eval_rows) / n, 2)

        criteria_breakdown = [
            CriteriaAverageItem(criterion="Logical Reasoning", average_score=avg_reasoning),
            CriteriaAverageItem(criterion="Clarity", average_score=avg_clarity),
            CriteriaAverageItem(criterion="Creativity", average_score=avg_creativity),
        ]
        score_progression = [
            MentorScorePoint(
                activity_title=act.title,
                learner_name=learner.name,
                score=ev.total_score,
                recorded_at=ev.created_at,
            )
            for ev, act, learner in eval_rows
        ]

    return MentorAnalyticsResponse(
        total_enrolled_learners=len(distinct_learners),
        activity_completion_rate=activity_completion_rate,
        average_evaluation_score=avg_eval_score,
        criteria_breakdown=criteria_breakdown,
        score_progression=score_progression,
        program_performance=program_performance,
        learner_progress=learner_reports,
    )
