import pytest

from fastapi.testclient import TestClient
from app.main import app


TEST_TOKEN = "test-owner-token-" + "a" * 48

TASK_ID = "00000000-0000-0000-0000-000000000001"


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv(
        "GITPILOT_OWNER_TOKEN",
        TEST_TOKEN
    )

    with TestClient(app) as client:
        yield client


PROTECTED_ENDPOINTS = [
    ("GET", "/api/v1/auth/me", None),
    ("GET", "/ready", None),
    ("GET", "/api/v1/repairs", None),
    ("GET", "/api/v1/repairs/cases", None),
    ("GET", f"/api/v1/repairs/{TASK_ID}", None),
    ("GET", f"/api/v1/repairs/{TASK_ID}/events", None),
    ("GET", "/api/v1/system/metrics", None),
    ("GET", "/api/v1/system/stalled", None),
    (
        "POST",
        "/api/v1/repairs",
        {"case_id": "nonexistent_case"}
    ),
    (
        "POST",
        "/api/v1/tasks/analyze",
        {
            "issue": "Test unauthorized repository access",
            "repository_url": "https://example.com/test"
        }
    ),
    (
        "POST",
        "/api/v1/tasks/github-issue",
        {"issue_url": "https://example.com/test"}
    )
]


@pytest.mark.parametrize(
    "method,path,payload",
    PROTECTED_ENDPOINTS
)
def test_missing_token(client, method, path, payload):
    response = client.request(
        method,
        path,
        json=payload
    )

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize(
    "method,path,payload",
    PROTECTED_ENDPOINTS
)
def test_invalid_token(client, method, path, payload):
    response = client.request(
        method,
        path,
        json=payload,
        headers={
            "Authorization": "Bearer incorrect-token"
        }
    )

    assert response.status_code == 401


def test_valid_owner_token(client):
    response = client.get(
        "/api/v1/auth/me",
        headers={
            "Authorization": f"Bearer {TEST_TOKEN}"
        }
    )

    assert response.status_code == 200
    assert response.json() == {"role": "owner"}


def test_public_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_missing_auth_configuration(client, monkeypatch):
    monkeypatch.delenv(
        "GITPILOT_OWNER_TOKEN",
        raising=False
    )

    response = client.get("/api/v1/auth/me")

    assert response.status_code == 503


def test_weak_auth_configuration(client, monkeypatch):
    monkeypatch.setenv(
        "GITPILOT_OWNER_TOKEN",
        "weak-token"
    )

    response = client.get(
        "/api/v1/auth/me",
        headers={
            "Authorization": "Bearer weak-token"
        }
    )

    assert response.status_code == 503
