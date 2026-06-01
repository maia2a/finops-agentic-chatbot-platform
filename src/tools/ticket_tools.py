import time
import uuid

from pydantic import BaseModel, Field

from src.shared.logging import get_logger

logger = get_logger(__name__)


class OptimizationTicketInput(BaseModel):
    recommendation: str = Field(..., min_length=10)
    provider: str = "aws"
    estimated_savings_usd: float = 0.0
    priority: str = "medium"


class OptimizationTicketOutput(BaseModel):
    ticket_id: str
    status: str
    recommendation: str
    provider: str
    estimated_savings_usd: float


def create_optimization_ticket(
    recommendation: str,
    provider: str = "aws",
    estimated_savings_usd: float = 0.0,
    priority: str = "medium",
) -> OptimizationTicketOutput:
    start = time.perf_counter()
    ticket_id = f"FINOPS-{uuid.uuid4().hex[:8].upper()}"
    logger.info(
        "tool_executed",
        tool="create_optimization_ticket",
        ticket_id=ticket_id,
        priority=priority,
        latency_ms=(time.perf_counter() - start) * 1000,
    )
    return OptimizationTicketOutput(
        ticket_id=ticket_id,
        status="open",
        recommendation=recommendation,
        provider=provider,
        estimated_savings_usd=estimated_savings_usd,
    )
