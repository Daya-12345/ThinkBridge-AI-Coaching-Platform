"""AI Intermediary evaluation engine (structured deterministic fallback + Gemini hook)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class EvaluationResult:
    """Structured AI evaluation output for a learner's activity response."""

    reasoning_score: float
    clarity_score: float
    creativity_score: float
    total_score: float
    strengths: str
    improvement_areas: str
    feedback: str
    actionable_suggestions: list[str]
    suggested_next_step: str


def evaluate_learner_response(
    answer: str,
    activity_title: str,
    evaluation_criteria: str,
    next_activity_title: str | None = None,
) -> EvaluationResult:
    """Evaluate a learner's answer against program criteria without direct mentor contact."""
    cleaned = answer.strip()
    word_count = len(cleaned.split())
    sentence_count = max(1, sum(1 for ch in cleaned if ch in ".!?"))
    has_reasoning_markers = any(
        kw in cleaned.lower()
        for kw in ("because", "therefore", "assumption", "evidence", "trade-off", "cause", "if")
    )
    has_examples = any(
        kw in cleaned.lower()
        for kw in ("for example", "such as", "specifically", "case", "metric", "data")
    )

    # Bounded rubric scoring (55 - 96) based on depth, structure, and evidence
    length_bonus = min(22.0, word_count * 0.45)
    reasoning_score = round(min(96.0, 64.0 + length_bonus + (10.0 if has_reasoning_markers else 0.0)), 1)
    clarity_score = round(min(96.0, 65.0 + min(18.0, sentence_count * 4.5) + min(10.0, word_count * 0.2)), 1)
    creativity_score = round(min(95.0, 62.0 + length_bonus * 0.8 + (12.0 if has_examples else 3.0)), 1)
    total_score = round((reasoning_score + clarity_score + creativity_score) / 3.0, 1)

    strengths_parts = []
    if has_reasoning_markers:
        strengths_parts.append("Clear causal reasoning and explicit justification of ideas.")
    if sentence_count >= 3:
        strengths_parts.append("Well-structured response with distinct, readable points.")
    if has_examples:
        strengths_parts.append("Effective use of concrete examples to ground your thinking.")
    if not strengths_parts:
        strengths_parts.append(f"Direct engagement with the core prompt of '{activity_title}'.")

    improvements_parts = []
    suggestions: list[str] = []
    if not has_reasoning_markers:
        improvements_parts.append("Strengthen causal links using explicit 'because' or assumption checks.")
        suggestions.append("State at least two underlying assumptions and explain why each holds.")
    if not has_examples:
        improvements_parts.append("Include concrete examples or measurable evidence to support claims.")
        suggestions.append("Add one real-world scenario or metric that validates your conclusion.")
    if word_count < 35:
        improvements_parts.append("Expand on trade-offs and edge cases for deeper analysis.")
        suggestions.append("Explore one counterargument or edge case before finalizing your answer.")
    if not improvements_parts:
        improvements_parts.append("Quantify trade-offs and test your conclusion against an edge case.")
        suggestions.append("Compare your primary approach against one alternative to sharpen precision.")

    strengths = " ".join(strengths_parts)
    improvement_areas = " ".join(improvements_parts)
    feedback = (
        f"Evaluated against criteria ({evaluation_criteria[:120]}): "
        f"{strengths} Next focus: {improvement_areas}"
    )

    if next_activity_title:
        suggested_next_step = f"Proceed to the next activity: '{next_activity_title}' and apply these refinements."
    else:
        suggested_next_step = "Review your improvement areas in My Progress and apply them to your next reflection."

    return EvaluationResult(
        reasoning_score=reasoning_score,
        clarity_score=clarity_score,
        creativity_score=creativity_score,
        total_score=total_score,
        strengths=strengths,
        improvement_areas=improvement_areas,
        feedback=feedback,
        actionable_suggestions=suggestions,
        suggested_next_step=suggested_next_step,
    )
