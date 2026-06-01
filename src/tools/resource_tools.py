import time

from pydantic import BaseModel
from sqlalchemy.orm import Session

from src.domain.finops.repository import FinOpsRepository
from src.shared.logging import get_logger

logger = get_logger(__name__)


class ResourceOwnerInput(BaseModel):
    resource_id: str


class ResourceOwnerOutput(BaseModel):
    resource_id: str
    owner_email: str | None
    team: str | None
    found: bool


class UntaggedResourcesInput(BaseModel):
    provider: str


class UntaggedResourcesOutput(BaseModel):
    provider: str
    count: int
    resources: list[dict]


def get_resource_owner(db: Session, resource_id: str) -> ResourceOwnerOutput:
    start = time.perf_counter()
    repo = FinOpsRepository(db)
    owner = repo.get_resource_owner(resource_id)
    logger.info(
        "tool_executed",
        tool="get_resource_owner",
        latency_ms=(time.perf_counter() - start) * 1000,
    )
    if not owner:
        return ResourceOwnerOutput(
            resource_id=resource_id, owner_email=None, team=None, found=False
        )
    return ResourceOwnerOutput(
        resource_id=resource_id,
        owner_email=owner.owner_email,
        team=owner.team,
        found=True,
    )


def list_untagged_resources(db: Session, provider: str) -> UntaggedResourcesOutput:
    start = time.perf_counter()
    repo = FinOpsRepository(db)
    resources = repo.list_untagged_resources(provider)
    payload = [
        {"resource_id": r.resource_id, "region": r.region, "provider": r.provider}
        for r in resources
    ]
    logger.info(
        "tool_executed",
        tool="list_untagged_resources",
        count=len(payload),
        latency_ms=(time.perf_counter() - start) * 1000,
    )
    return UntaggedResourcesOutput(provider=provider, count=len(payload), resources=payload)
