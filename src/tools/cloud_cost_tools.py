import time
from datetime import date, datetime

from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from src.domain.finops.repository import FinOpsRepository
from src.shared.logging import get_logger

logger = get_logger(__name__)


class MonthlySpendInput(BaseModel):
    provider: str = Field(..., examples=["aws"])
    month: str = Field(..., description="YYYY-MM", examples=["2025-05"])


class MonthlySpendOutput(BaseModel):
    provider: str
    month: str
    total_usd: float


class TopServicesInput(BaseModel):
    provider: str
    month: str
    limit: int = Field(default=5, ge=1, le=20)


class TopServicesOutput(BaseModel):
    provider: str
    month: str
    services: list[dict]


class AnomalyInput(BaseModel):
    provider: str
    month: str


class AnomalyOutput(BaseModel):
    provider: str
    month: str
    current_spend_usd: float
    previous_spend_usd: float
    change_percent: float
    is_anomaly: bool
    threshold_percent: float = 10.0


def _parse_month(month: str) -> date:
    dt = datetime.strptime(month, "%Y-%m")
    return date(dt.year, dt.month, 1)


def get_monthly_cloud_spend(db: Session, provider: str, month: str) -> MonthlySpendOutput:
    start = time.perf_counter()
    repo = FinOpsRepository(db)
    month_date = _parse_month(month)
    total = repo.get_monthly_spend(provider, month_date)
    logger.info(
        "tool_executed",
        tool="get_monthly_cloud_spend",
        latency_ms=(time.perf_counter() - start) * 1000,
    )
    return MonthlySpendOutput(provider=provider, month=month, total_usd=total)


def list_top_cost_services(
    db: Session, provider: str, month: str, limit: int = 5
) -> TopServicesOutput:
    start = time.perf_counter()
    repo = FinOpsRepository(db)
    month_date = _parse_month(month)
    services = repo.list_top_cost_services(provider, month_date, limit)
    logger.info(
        "tool_executed",
        tool="list_top_cost_services",
        latency_ms=(time.perf_counter() - start) * 1000,
    )
    return TopServicesOutput(provider=provider, month=month, services=services)


def detect_cost_anomaly(db: Session, provider: str, month: str) -> AnomalyOutput:
    start = time.perf_counter()
    repo = FinOpsRepository(db)
    month_date = _parse_month(month)
    current = repo.get_monthly_spend(provider, month_date)
    previous = repo.get_previous_month_spend(provider, month_date)
    change = ((current - previous) / previous * 100) if previous else 0.0
    is_anomaly = change > 10.0
    logger.info(
        "tool_executed",
        tool="detect_cost_anomaly",
        is_anomaly=is_anomaly,
        latency_ms=(time.perf_counter() - start) * 1000,
    )
    return AnomalyOutput(
        provider=provider,
        month=month,
        current_spend_usd=current,
        previous_spend_usd=previous,
        change_percent=round(change, 2),
        is_anomaly=is_anomaly,
    )
