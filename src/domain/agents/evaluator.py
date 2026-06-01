from sqlalchemy.orm import Session

from src.domain.finops import models
from src.domain.rag.prompt_manager import PromptManager
from src.integrations.llm.factory import get_llm_provider


def evaluate_response(
    db: Session,
    *,
    question_id: str,
    expected_tools: list[str],
    expected_sources: list[str],
    tools_used: list[str],
    retrieved_sources: list[dict],
    answer: str,
    fallback_used: bool,
    expect_fallback: bool,
    agent_run_id: str | None = None,
) -> models.EvaluationResult:
    tool_selection = _score_tool_selection(expected_tools, tools_used)
    context_relevance = _score_context_relevance(expected_sources, retrieved_sources)
    groundedness = _score_groundedness(answer, tools_used, retrieved_sources)
    completeness = _score_completeness(answer)
    fallback_correctness = 1.0 if fallback_used == expect_fallback else 0.0

    overall = (
        tool_selection * 0.25
        + context_relevance * 0.2
        + groundedness * 0.25
        + completeness * 0.2
        + fallback_correctness * 0.1
    )

    pm = PromptManager(db)
    _ = pm.get_active("evaluation_prompt")
    _ = get_llm_provider()

    result = models.EvaluationResult(
        question_id=question_id,
        agent_run_id=agent_run_id,
        tool_selection_score=tool_selection,
        context_relevance_score=context_relevance,
        groundedness_score=groundedness,
        completeness_score=completeness,
        fallback_correctness_score=fallback_correctness,
        overall_score=round(overall, 3),
        details={
            "expected_tools": expected_tools,
            "tools_used": tools_used,
            "expected_sources": expected_sources,
            "fallback_used": fallback_used,
        },
    )
    db.add(result)
    db.commit()
    db.refresh(result)
    return result


def _score_tool_selection(expected: list[str], used: list[str]) -> float:
    if not expected:
        return 1.0 if not used else 0.5
    hits = sum(1 for t in expected if t in used)
    return hits / len(expected)


def _score_context_relevance(expected: list[str], sources: list[dict]) -> float:
    if not expected:
        return 1.0
    found = {s.get("metadata", {}).get("doc_id", "") for s in sources}
    hits = sum(1 for e in expected if any(e in f for f in found))
    return hits / len(expected) if expected else 0.0


def _score_groundedness(answer: str, tools_used: list[str], sources: list[dict]) -> float:
    score = 0.3
    if tools_used:
        score += 0.35
    if sources:
        score += 0.25
    if any(token in answer.lower() for token in ("usd", "policy", "provider", "service")):
        score += 0.1
    return min(score, 1.0)


def _score_completeness(answer: str) -> float:
    if len(answer) < 40:
        return 0.3
    if len(answer) < 120:
        return 0.7
    return 1.0
