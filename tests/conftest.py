import pytest

from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture
def authenticated_client(monkeypatch):
    token = "test-owner-token-" + "b" * 48

    monkeypatch.setenv(
        "GITPILOT_OWNER_TOKEN",
        token
    )

    with TestClient(
        app,
        headers={
            "Authorization": f"Bearer {token}"
        }
    ) as client:
        yield client
