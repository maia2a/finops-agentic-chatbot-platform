def test_optimization_creates_recommendation_and_ticket(client):
    response = client.post(
        "/chat",
        json={
            "session_id": "session_action",
            "message": "Create an optimization recommendation for idle EC2 instances.",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["intent"] == "optimization_recommendation"
    action_types = [a["type"] for a in data["downstream_actions"]]
    assert "optimization_recommendation" in action_types

    recs = client.get("/recommendations")
    assert recs.status_code == 200
    assert len(recs.json()) >= 1
