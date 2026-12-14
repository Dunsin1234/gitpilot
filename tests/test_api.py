from fastapi.testclient import TestClient
from unittest.mock import patch

from app.main import app


client = TestClient(app)


def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_agents():
    response = client.get("/agents")

    assert response.status_code == 200
    assert "analysis" in response.json()["active"]
    assert "planning" in response.json()["active"]


def test_invalid_issue():
    response = client.post(
        "/api/v1/tasks/analyze",
        json={"issue": ""}
    )

    assert response.status_code == 422


def test_analyze_task():
    issue = "Database query is running slowly"

    mock_result = {
        "issue": issue,
        "analysis": "Possible missing database index",
        "plan": "Analyze query and add appropriate index"
    }

    with patch(
        "app.api.tasks.workflow.invoke",
        return_value=mock_result
    ):
        response = client.post(
            "/api/v1/tasks/analyze",
            json={"issue": issue}
        )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "completed"
    assert data["issue"] == issue
    assert data["analysis"] == mock_result["analysis"]
    assert data["plan"] == mock_result["plan"]
    assert data["execution_time"] >= 0


def test_workflow_failure():
    with patch(
        "app.api.tasks.workflow.invoke",
        side_effect=RuntimeError("Provider unavailable")
    ):
        response = client.post(
            "/api/v1/tasks/analyze",
            json={"issue": "Database query is running slowly"}
        )

    assert response.status_code == 500


import pytest


@pytest.fixture(autouse=True)
def configure_authenticated_client(
    authenticated_client, monkeypatch
):
    monkeypatch.setitem(
        globals(),
        "client",
        authenticated_client
    )
