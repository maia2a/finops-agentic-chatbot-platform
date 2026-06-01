from sqlalchemy.orm import Session

from src.domain.finops.repository import FinOpsRepository
from src.tools.ticket_tools import create_optimization_ticket


def dispatch_actions(
    db: Session,
    *,
    session_id: str,
    agent_run_id: str,
    intent: str,
    provider: str,
    tool_outputs: dict,
    answer: str,
) -> list[dict]:
    actions: list[dict] = []
    repo = FinOpsRepository(db)

    if intent == "optimization_recommendation":
        idle = tool_outputs.get("idle_resources", [])
        savings = len(idle) * 150.0
        recommendation = (
            "Terminate or rightsizing idle EC2 instances identified by FinOps analysis."
        )
        ticket = create_optimization_ticket(
            recommendation=recommendation,
            provider=provider,
            estimated_savings_usd=savings,
        )
        rec = repo.create_recommendation(
            session_id=session_id,
            agent_run_id=agent_run_id,
            provider=provider,
            recommendation_type="idle_ec2",
            title="Idle EC2 optimization",
            description=recommendation,
            estimated_savings_usd=savings,
            ticket_id=ticket.ticket_id,
        )
        actions.append(
            {
                "type": "optimization_recommendation",
                "recommendation_id": rec.id,
                "ticket_id": ticket.ticket_id,
            }
        )
        actions.append({"type": "audit_log", "event": "recommendation_created", "id": rec.id})

    if intent == "cost_anomaly_analysis" and tool_outputs.get("anomaly", {}).get("is_anomaly"):
        recommendation = "Investigate AWS spend spike; review top services and recent deployments."
        ticket = create_optimization_ticket(
            recommendation=recommendation,
            provider=provider,
            estimated_savings_usd=0.0,
            priority="high",
        )
        rec = repo.create_recommendation(
            session_id=session_id,
            agent_run_id=agent_run_id,
            provider=provider,
            recommendation_type="cost_anomaly",
            title="Cost anomaly investigation",
            description=recommendation,
            estimated_savings_usd=0.0,
            ticket_id=ticket.ticket_id,
        )
        actions.append({"type": "ticket", "ticket_id": ticket.ticket_id, "recommendation_id": rec.id})
        actions.append({"type": "audit_log", "event": "anomaly_ticket_created"})

    actions.append(
        {
            "type": "chat_response",
            "session_id": session_id,
            "summary": answer[:500],
        }
    )
    return actions
