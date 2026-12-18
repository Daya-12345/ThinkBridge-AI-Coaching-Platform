"""CRUD and authorization services for Activity."""

import json

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError
from app.models.activity import Activity
from app.models.enrollment import Enrollment
from app.models.program import CoachingProgram
from app.models.user import User
from app.schemas.activity import ActivityCreate, ActivityUpdate
from app.schemas.ai import (
    AIDifficultyTitle,
    GenerateActivitiesRequest,
    GenerateActivitiesResponse,
    GeneratedActivitiesPayload,
    GeneratedActivityItem,
)
from app.services import ai_service, prompt_service
from app.services.common import (
    ensure_program_access,
    ensure_program_owner,
    get_or_404,
    paginate_query,
)


def create_activity_authorized(
    db: Session,
    payload: ActivityCreate,
    current_user: User,
) -> Activity:
    """Create a learning activity within a program owned by current_user."""
    program = get_or_404(db, CoachingProgram, payload.program_id, "CoachingProgram")
    ensure_program_owner(program, current_user)

    existing = db.execute(
        select(Activity).where(
            Activity.program_id == payload.program_id,
            Activity.sequence_number == payload.sequence_number,
        )
    ).scalar_one_or_none()
    if existing is not None:
        raise ConflictError(
            f"Activity with sequence_number {payload.sequence_number} already exists "
            f"in program {payload.program_id}."
        )

    activity = Activity(
        program_id=payload.program_id,
        title=payload.title.strip(),
        instructions=payload.instructions.strip(),
        activity_type=payload.activity_type.strip(),
        difficulty=payload.difficulty,
        sequence_number=payload.sequence_number,
        due_date=payload.due_date,
    )
    db.add(activity)
    db.commit()
    db.refresh(activity)
    return activity


def get_activity_authorized(
    db: Session,
    activity_id: int,
    current_user: User,
) -> Activity:
    """Retrieve an activity if current_user owns its program or is enrolled."""
    activity = get_or_404(db, Activity, activity_id, "Activity")
    ensure_program_access(db, activity.program, current_user)
    return activity


def list_activities_authorized(
    db: Session,
    current_user: User,
    skip: int = 0,
    limit: int = 20,
    program_id: int | None = None,
) -> tuple[list[Activity], int]:
    """List activities scoped to programs current_user owns or is enrolled in."""
    if program_id is not None:
        program = get_or_404(db, CoachingProgram, program_id, "CoachingProgram")
        ensure_program_access(db, program, current_user)

    if current_user.role == "mentor":
        stmt = (
            select(Activity)
            .join(CoachingProgram, Activity.program_id == CoachingProgram.id)
            .where(CoachingProgram.mentor_id == current_user.id)
            .order_by(Activity.sequence_number.asc(), Activity.id.asc())
        )
    else:
        stmt = (
            select(Activity)
            .join(Enrollment, Enrollment.program_id == Activity.program_id)
            .where(Enrollment.learner_id == current_user.id)
            .order_by(Activity.sequence_number.asc(), Activity.id.asc())
        )

    if program_id is not None:
        stmt = stmt.where(Activity.program_id == program_id)
    return paginate_query(db, stmt, skip, limit)


def update_activity_authorized(
    db: Session,
    activity_id: int,
    payload: ActivityUpdate,
    current_user: User,
) -> Activity:
    """Update an activity owned by current_user."""
    activity = get_or_404(db, Activity, activity_id, "Activity")
    ensure_program_owner(activity.program, current_user)
    updates = payload.model_dump(exclude_unset=True)

    new_seq = updates.get("sequence_number")
    if new_seq is not None and new_seq != activity.sequence_number:
        conflict = db.execute(
            select(Activity).where(
                Activity.program_id == activity.program_id,
                Activity.sequence_number == new_seq,
                Activity.id != activity.id,
            )
        ).scalar_one_or_none()
        if conflict is not None:
            raise ConflictError(
                f"Activity with sequence_number {new_seq} already exists "
                f"in program {activity.program_id}."
            )

    for field, value in updates.items():
        if isinstance(value, str):
            value = value.strip()
        setattr(activity, field, value)

    db.commit()
    db.refresh(activity)
    return activity


def delete_activity_authorized(
    db: Session,
    activity_id: int,
    current_user: User,
) -> None:
    """Delete an activity owned by current_user."""
    activity = get_or_404(db, Activity, activity_id, "Activity")
    ensure_program_owner(activity.program, current_user)
    db.delete(activity)
    db.commit()


def _generate_mock_activities(payload: GenerateActivitiesRequest) -> list[GeneratedActivityItem]:
    """Generate deterministic demo coaching activities when AI_PROVIDER=mock."""
    difficulty: AIDifficultyTitle = payload.difficulty_level  # already normalized
    templates = [
        (
            "Assumption Mapping",
            "Identify and stress-test hidden assumptions in a core decision.",
            f"Examine the core goal of '{payload.program_title}' and list three unstated assumptions.",
            "List 3 assumptions, explain why each could fail, and propose one test for each.",
            "Numbered list with Assumption, Risk, and Validation Test.",
        ),
        (
            "Causal Root-Cause Breakdown",
            "Trace symptoms back to their underlying structural causes.",
            f"Analyze a recurring bottleneck related to: {payload.learning_goal}",
            "Separate symptoms from root causes using a 3-step causal chain and propose one fix.",
            "Structured 3-step causal chain followed by a 1-paragraph intervention.",
        ),
        (
            "Steelman Counterargument",
            "Strengthen decision-making by arguing the strongest opposing view.",
            f"Take your preferred approach to '{payload.program_title}' and argue against it.",
            "Present the strongest counterargument, identify trade-offs, and refine your stance.",
            "Two short sections: Strongest Counterargument and Revised Position.",
        ),
        (
            "Creative Constraint Synthesis",
            "Generate novel solutions under explicit resource or time constraints.",
            f"Solve a challenge in '{payload.program_title}' with half the usual time and budget.",
            "Propose two distinct approaches, compare clarity and feasibility, and pick one.",
            "Comparison of 2 options plus final selection rationale.",
        ),
    ]

    criteria_list = [
        item.strip()
        for item in payload.evaluation_criteria.split(",")
        if item.strip()
    ] or ["Logical reasoning", "Clarity", "Creativity"]

    items: list[GeneratedActivityItem] = []
    for idx in range(payload.num_activities):
        title, desc, prob, instr, fmt = templates[idx % len(templates)]
        suffix = f" (Part {idx + 1})" if idx >= len(templates) else ""
        items.append(
            GeneratedActivityItem(
                title=f"{title}{suffix}",
                description=desc,
                problem_statement=prob,
                instructions=instr,
                expected_response_format=fmt,
                difficulty=difficulty,
                evaluation_criteria=criteria_list,
            )
        )
    return items


def generate_activities_with_ai(
    payload: GenerateActivitiesRequest,
    groq_client=None,
) -> GenerateActivitiesResponse:
    """Generate structured coaching activities using Groq or deterministic mock mode."""
    if ai_service.is_mock_mode() and groq_client is None:
        return GenerateActivitiesResponse(
            ai_mode="mock",
            is_demo=True,
            demo_label="Demo AI Response",
            activities=_generate_mock_activities(payload),
        )

    system_prompt, user_prompt = prompt_service.build_activity_generation_prompts(
        program_title=payload.program_title,
        description=payload.description,
        learning_goal=payload.learning_goal,
        mentor_instructions=payload.mentor_instructions,
        evaluation_criteria=payload.evaluation_criteria,
        difficulty_level=payload.difficulty_level,
        duration_days=payload.duration_days,
        num_activities=payload.num_activities,
    )

    generated = ai_service.call_groq_json(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        response_schema=GeneratedActivitiesPayload,
        temperature=0.4,
        client=groq_client,
    )

    # Deduplicate titles and trim to requested count
    seen_titles: set[str] = set()
    unique_activities: list[GeneratedActivityItem] = []
    for item in generated.activities:
        key = item.title.strip().lower()
        if key not in seen_titles:
            seen_titles.add(key)
            unique_activities.append(item)

    if not unique_activities:
        raise ai_service.AIServiceError("AI provider generated no valid distinct activities.")

    return GenerateActivitiesResponse(
        ai_mode="groq",
        is_demo=False,
        demo_label=None,
        activities=unique_activities[: payload.num_activities],
    )


def save_generated_activities_authorized(
    db: Session,
    program_id: int,
    activities: list[GeneratedActivityItem],
    current_user: User,
) -> list[Activity]:
    """Validate ownership and persist mentor-approved AI-generated activities."""
    program = get_or_404(db, CoachingProgram, program_id, "CoachingProgram")
    ensure_program_owner(program, current_user)

    max_seq = db.execute(
        select(func.coalesce(func.max(Activity.sequence_number), 0)).where(
            Activity.program_id == program_id
        )
    ).scalar_one()

    saved: list[Activity] = []
    for offset, item in enumerate(activities, start=1):
        full_instructions = (
            f"{item.problem_statement.strip()}\n\n"
            f"Instructions: {item.instructions.strip()}\n"
            f"Expected Format: {item.expected_response_format.strip()}"
        )
        activity = Activity(
            program_id=program_id,
            title=item.title.strip(),
            description=item.description.strip(),
            problem_statement=item.problem_statement.strip(),
            instructions=full_instructions,
            expected_response_format=item.expected_response_format.strip(),
            evaluation_criteria_json=json.dumps(item.evaluation_criteria),
            activity_type="ai_generated",
            difficulty=item.difficulty.lower(),
            sequence_number=int(max_seq) + offset,
        )
        db.add(activity)
        saved.append(activity)

    db.commit()
    for act in saved:
        db.refresh(act)
    return saved
