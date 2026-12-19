from datetime import date, timedelta

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_liveness_endpoint():
    response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json()["status"] == "alive"


def test_plan_preview_endpoint():
    response = client.post(
        "/api/v1/agent/plan-preview",
        json={
            "relocation": {
                "destination_city": "Bengaluru",
                "destination_locality": "Whitefield",
                "move_date": (date.today() + timedelta(days=14)).isoformat(),
                "accommodation_status": "secured",
                "service_needs": ["internet", "home_cleaning"],
            }
        },
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["tasks"]
    assert payload["agent_trace"]
    assert payload["destination"] == "Whitefield, Bengaluru"
