from src.domain.agents.evaluator import evaluate_response


def test_evaluation_scores(db_session):
    result = evaluate_response(
        db_session,
        question_id="test_q",
        expected_tools=["detect_cost_anomaly"],
        expected_sources=["cost_anomaly_policy"],
        tools_used=["detect_cost_anomaly", "list_top_cost_services"],
        retrieved_sources=[{"metadata": {"doc_id": "cost_anomaly_policy"}, "content": "policy"}],
        answer="AWS spend increased 15% with anomaly detected. Top service EC2.",
        fallback_used=False,
        expect_fallback=False,
    )
    assert result.overall_score >= 0.7


def test_run_evaluations_endpoint(client):
    response = client.post("/evaluations/run")
    assert response.status_code == 200
    assert response.json()["success"] is True
