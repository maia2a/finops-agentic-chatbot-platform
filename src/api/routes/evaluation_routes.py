import json
from pathlib import Path

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.database.session import get_db
from src.domain.agents.evaluator import evaluate_response
from src.domain.agents.workflow import AgentWorkflow
from src.domain.finops.repository import FinOpsRepository
from src.domain.finops.schemas import EvaluationResultOut
from src.shared.responses import APIResponse

router = APIRouter(prefix="/evaluations", tags=["evaluations"])

GOLDEN_PATH = Path(__file__).resolve().parents[3] / "evaluation" / "golden_questions.json"


@router.get("")
def list_evaluations(db: Session = Depends(get_db)):
    repo = FinOpsRepository(db)
    results = repo.list_evaluations()
    return [EvaluationResultOut.model_validate(r) for r in results]


@router.post("/run")
def run_evaluations(db: Session = Depends(get_db)):
    if not GOLDEN_PATH.exists():
        return APIResponse(success=False, message="golden_questions.json not found")

    golden = json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))
    workflow = AgentWorkflow(db)
    summary = []

    for item in golden:
        session_id = f"eval_{item['id']}"
        result = workflow.run(session_id, item["question"])
        eval_result = evaluate_response(
            db,
            question_id=item["id"],
            expected_tools=item.get("expected_tools", []),
            expected_sources=item.get("expected_sources", []),
            tools_used=result.get("tools_used", []),
            retrieved_sources=result.get("retrieved_sources", []),
            answer=result.get("answer", ""),
            fallback_used=result.get("fallback_used", False),
            expect_fallback=item.get("expect_fallback", False),
            agent_run_id=result.get("agent_run_id"),
        )
        summary.append(
            {
                "question_id": item["id"],
                "overall_score": eval_result.overall_score,
                "intent": result.get("intent"),
            }
        )

    avg = sum(s["overall_score"] for s in summary) / len(summary) if summary else 0
    return APIResponse(data={"results": summary, "average_score": round(avg, 3)})
