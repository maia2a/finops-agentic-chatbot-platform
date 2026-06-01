from src.tools.cloud_cost_tools import (
    detect_cost_anomaly,
    get_monthly_cloud_spend,
    list_top_cost_services,
)
from src.tools.resource_tools import get_resource_owner, list_untagged_resources
from src.tools.ticket_tools import create_optimization_ticket


def test_get_monthly_cloud_spend(db_session):
    result = get_monthly_cloud_spend(db_session, "aws", "2025-05")
    assert result.total_usd > 0


def test_list_top_cost_services(db_session):
    result = list_top_cost_services(db_session, "aws", "2025-05", 3)
    assert len(result.services) == 3


def test_detect_cost_anomaly(db_session):
    result = detect_cost_anomaly(db_session, "aws", "2025-05")
    assert result.is_anomaly is True
    assert result.change_percent > 10


def test_get_resource_owner(db_session):
    result = get_resource_owner(db_session, "i-0abc123")
    assert result.found is True
    assert result.team == "platform"


def test_list_untagged_resources(db_session):
    result = list_untagged_resources(db_session, "aws")
    assert result.count >= 1


def test_create_optimization_ticket():
    ticket = create_optimization_ticket("Rightsize idle EC2", provider="aws", estimated_savings_usd=500)
    assert ticket.ticket_id.startswith("FINOPS-")
