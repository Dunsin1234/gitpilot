import pytest

from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture
def authenticated_client(monkeypatch):
    monkeypatch.setattr(
        "app.security.abuse.consume_budget",
        lambda *args, **kwargs: None
    )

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
