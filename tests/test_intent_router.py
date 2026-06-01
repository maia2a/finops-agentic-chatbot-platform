from src.domain.agents.router import route_intent, route_intent_rules


def test_route_intent_rules_anomaly():
    assert route_intent_rules("Why did AWS spend increase last month?") == "cost_anomaly_analysis"


def test_route_intent_rules_budget():
    assert route_intent_rules("Which services are above budget?") == "budget_check"


def test_route_intent_rules_tagging(db_session):
    assert route_intent(db_session, "What policy applies to untagged resources?") == "tagging_policy"
