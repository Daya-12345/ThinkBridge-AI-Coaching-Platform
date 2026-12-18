"""CRUD and authorization services for Evaluation."""

import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, ConflictError, ForbiddenError
from app.models.activity import Activity
from app.models.evaluation import Evaluation
from app.models.program import CoachingProgram
from app.models.progress import ProgressRecord
from app.models.response import Response
from app.models.user import User
from app.schemas.ai import AIEvaluationLLMOutput, AIEvaluationResult
from app.schemas.evaluation import EvaluationCreate, EvaluationUpdate
from app.services import ai_service, prompt_service
from app.services.common import ensure_program_owner, get_or_404, paginate_query


def _compute_total_score(reasoning: float, clarity: float, creativity: float) -> float:
    """Compute average total score rounded to two decimal places."""
    return round((reasoning + clarity + creativity) / 3.0, 2)


def create_evaluation_authorized(
    db: Session,
    payload: EvaluationCreate,
    current_user: User,
) -> Evaluation:
    """Create an evaluation for a response in a program owned by current_user."""
    response = get_or_404(db, Response, payload.response_id, "Response")
    ensure_program_owner(response.activity.program, current_user)

    existing = db.execute(
        select(Evaluation).where(Evaluation.response_id == payload.response_id)
    ).scalar_one_or_none()
    if existing is not None:
        raise ConflictError(f"Evaluation for response {payload.response_id} already exists.")

    total_score = (
        payload.total_score
        if payload.total_score is not None
        else _compute_total_score(
            payload.reasoning_score,
            payload.clarity_score,
            payload.creativity_score,
        )
    )

    evaluation = Evaluation(
        response_id=payload.response_id,
        reasoning_score=payload.reasoning_score,
        clarity_score=payload.clarity_score,
        creativity_score=payload.creativity_score,
        total_score=total_score,
        strengths=payload.strengths.strip(),
        improvement_areas=payload.improvement_areas.strip(),
        feedback=payload.feedback.strip(),
    )
    db.add(evaluation)
    db.commit()
    db.refresh(evaluation)
    return evaluation


def get_evaluation_authorized(
    db: Session,
    evaluation_id: int,
    current_user: User,
) -> Evaluation:
    """Retrieve an evaluation if current_user is the learner or owning mentor."""
    evaluation = get_or_404(db, Evaluation, evaluation_id, "Evaluation")
    if current_user.role == "mentor":
        ensure_program_owner(evaluation.response.activity.program, current_user)
    elif evaluation.response.learner_id != current_user.id:
        raise ForbiddenError("You can only view evaluations for your own responses.")
    return evaluation


def list_evaluations_authorized(
    db: Session,
    current_user: User,
    skip: int = 0,
    limit: int = 20,
    response_id: int | None = None,
) -> tuple[list[Evaluation], int]:
    """List evaluations scoped to current_user's role."""
    if response_id is not None:
        response = get_or_404(db, Response, response_id, "Response")
        if current_user.role == "mentor":
            ensure_program_owner(response.activity.program, current_user)
        elif response.learner_id != current_user.id:
            raise ForbiddenError("You can only view evaluations for your own responses.")

    if current_user.role == "mentor":
        stmt = (
            select(Evaluation)
            .join(Response, Evaluation.response_id == Response.id)
            .join(Activity, Response.activity_id == Activity.id)
            .join(CoachingProgram, Activity.program_id == CoachingProgram.id)
            .where(CoachingProgram.mentor_id == current_user.id)
            .order_by(Evaluation.id.desc())
        )
    else:
        stmt = (
            select(Evaluation)
            .join(Response, Evaluation.response_id == Response.id)
            .where(Response.learner_id == current_user.id)
            .order_by(Evaluation.id.desc())
        )

    if response_id is not None:
        stmt = stmt.where(Evaluation.response_id == response_id)
    return paginate_query(db, stmt, skip, limit)


def update_evaluation_authorized(
    db: Session,
    evaluation_id: int,
    payload: EvaluationUpdate,
    current_user: User,
) -> Evaluation:
    """Update an evaluation (owning mentor only)."""
    evaluation = get_or_404(db, Evaluation, evaluation_id, "Evaluation")
    ensure_program_owner(evaluation.response.activity.program, current_user)
    updates = payload.model_dump(exclude_unset=True)

    for field, value in updates.items():
        if isinstance(value, str):
            value = value.strip()
        setattr(evaluation, field, value)

    if "total_score" not in updates and any(
        k in updates for k in ("reasoning_score", "clarity_score", "creativity_score")
    ):
        evaluation.total_score = _compute_total_score(
            evaluation.reasoning_score,
            evaluation.clarity_score,
            evaluation.creativity_score,
        )

    db.commit()
    db.refresh(evaluation)
    return evaluation


def delete_evaluation_authorized(
    db: Session,
    evaluation_id: int,
    current_user: User,
) -> None:
    """Delete an evaluation (owning mentor only)."""
    evaluation = get_or_404(db, Evaluation, evaluation_id, "Evaluation")
    ensure_program_owner(evaluation.response.activity.program, current_user)
    db.delete(evaluation)
    db.commit()


def compute_arithmetic_mean(reasoning: float, clarity: float, creativity: float) -> float:
    """Compute arithmetic mean of the three 0-10 rubric scores rounded to 2 decimals."""
    return round((reasoning + clarity + creativity) / 3.0, 2)


def _evaluate_mock_response(
    answer: str,
    activity_title: str,
    next_activity_title: str | None,
) -> AIEvaluationResult:
    """Generate a deterministic, clearly labelled Demo AI Response on the 0-10 scale."""
    cleaned = answer.strip()
    lower = cleaned.lower()
    words = cleaned.split()

    if len(words) < 3:
        reasoning, clarity, creativity = 2.0, 2.5, 2.0
        strengths = ["Submitted an initial attempt for the activity."]
        improvements = [
            "Provide a complete response addressing the activity instructions.",
            "Include reasoning and at least one supporting example.",
        ]
        evidence = [f"Response contained only {len(words)} word(s), which is insufficient to assess reasoning."]
        feedback = (
            "[Demo AI Response] Your submission is too brief to evaluate your full reasoning. "
            "Please expand on your thinking process and explain why your conclusion holds."
        )
        suggestions = [
            "Explain your core claim in 2-3 clear sentences.",
            "Add one concrete example or assumption check.",
        ]
    else:
        has_reasoning = any(
            kw in lower for kw in ("because", "therefore", "assumption", "evidence", "trade-off", "cause", "if")
        )
        has_examples = any(
            kw in lower for kw in ("for example", "such as", "specifically", "case", "metric", "data")
        )
        reasoning = 8.0 if has_reasoning else 6.0
        clarity = 8.0 if len(words) >= 12 else 6.5
        creativity = 8.0 if has_examples else 6.5

        strengths = [
            f"Addressed the core prompt of '{activity_title}'."
            if not has_reasoning
            else "Demonstrated explicit causal reasoning in your explanation."
        ]
        if has_examples:
            strengths.append("Grounded your reasoning with a concrete example.")

        improvements = []
        suggestions = []
        if not has_reasoning:
            improvements.append("Explain the reasoning behind your proposed solution.")
            suggestions.append("Use explicit cause-and-effect statements ('because', 'therefore').")
        if not has_examples:
            improvements.append("Support your answer with a concrete example or evidence.")
            suggestions.append("Add one specific scenario illustrating your point.")
        if not improvements:
            improvements.append("Consider addressing a potential counterargument or edge case.")
            suggestions.append("Briefly test your conclusion against one alternative perspective.")

        snippet = cleaned[:80] + ("..." if len(cleaned) > 80 else "")
        evidence = [f"Observed response excerpt: \"{snippet}\""]
        feedback = (
            f"[Demo AI Response] Constructive demo evaluation for '{activity_title}': "
            f"{strengths[0]} Focus next on: {improvements[0]}"
        )

    total = compute_arithmetic_mean(reasoning, clarity, creativity)
    next_step = (
        f"Continue to '{next_activity_title}'"
        if next_activity_title
        else "Review your improvement areas in My Progress"
    )

    return AIEvaluationResult(
        reasoning_score=reasoning,
        clarity_score=clarity,
        creativity_score=creativity,
        total_score=total,
        strengths=strengths,
        improvement_areas=improvements,
        evidence=evidence,
        feedback=feedback,
        suggestions=suggestions,
        recommended_next_activity=next_step,
        ai_mode="mock",
        is_demo=True,
        demo_label="Demo AI Response",
    )


def evaluate_response_with_ai(
    *,
    db: Session,
    response: Response,
    activity: Activity,
    program: CoachingProgram,
    next_activity_title: str | None = None,
    groq_client=None,
) -> tuple[Evaluation, AIEvaluationResult]:
    """Evaluate a learner's response via Groq (or mock mode) and persist Evaluation + ProgressRecord."""
    if not response.answer or not response.answer.strip():
        raise BadRequestError("Submitted answer cannot be empty.")

    if ai_service.is_mock_mode() and groq_client is None:
        ai_result = _evaluate_mock_response(
            answer=response.answer,
            activity_title=activity.title,
            next_activity_title=next_activity_title,
        )
    else:
        system_prompt, user_prompt = prompt_service.build_evaluation_prompts(
            learning_goal=program.learning_goal,
            mentor_instructions=program.description,
            evaluation_criteria=program.evaluation_criteria,
            activity_title=activity.title,
            activity_instructions=activity.instructions,
            expected_format=activity.expected_response_format or "Clear structured written response",
            learner_answer=response.answer,
        )
        llm_out = ai_service.call_groq_json(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            response_schema=AIEvaluationLLMOutput,
            temperature=0.2,
            client=groq_client,
        )
        total = compute_arithmetic_mean(
            llm_out.reasoning_score,
            llm_out.clarity_score,
            llm_out.creativity_score,
        )
        ai_result = AIEvaluationResult(
            reasoning_score=llm_out.reasoning_score,
            clarity_score=llm_out.clarity_score,
            creativity_score=llm_out.creativity_score,
            total_score=total,
            strengths=llm_out.strengths,
            improvement_areas=llm_out.improvement_areas,
            evidence=llm_out.evidence,
            feedback=llm_out.feedback,
            suggestions=llm_out.suggestions,
            recommended_next_activity=llm_out.recommended_next_activity,
            ai_mode="groq",
            is_demo=False,
            demo_label=None,
        )

    evaluation = Evaluation(
        response_id=response.id,
        reasoning_score=ai_result.reasoning_score,
        clarity_score=ai_result.clarity_score,
        creativity_score=ai_result.creativity_score,
        total_score=ai_result.total_score,
        strengths="; ".join(ai_result.strengths),
        improvement_areas="; ".join(ai_result.improvement_areas),
        evidence_json=json.dumps(ai_result.evidence),
        suggestions_json=json.dumps(ai_result.suggestions),
        recommended_next_activity=ai_result.recommended_next_activity,
        ai_mode=ai_result.ai_mode,
        is_demo=ai_result.is_demo,
        feedback=ai_result.feedback,
    )
    db.add(evaluation)

    progress_record = ProgressRecord(
        learner_id=response.learner_id,
        program_id=program.id,
        activity_id=activity.id,
        score=ai_result.total_score,
    )
    db.add(progress_record)
    db.commit()
    db.refresh(evaluation)
    return evaluation, ai_result
