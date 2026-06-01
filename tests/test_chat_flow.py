def test_chat_flow_complete(client):
    response = client.post(
        "/chat",
        json={
            "session_id": "session_test_001",
            "message": "Why did AWS spend increase last month?",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert "answer" in data
    assert data["intent"] == "cost_anomaly_analysis"
    assert "detect_cost_anomaly" in data["tools_used"]
    assert len(data["answer"]) > 20


def test_get_session(client):
    client.post(
        "/chat",
        json={"session_id": "session_hist", "message": "Which services are above budget?"},
    )
    response = client.get("/sessions/session_hist")
    assert response.status_code == 200
    assert response.json()["data"]["session_id"] == "session_hist"
