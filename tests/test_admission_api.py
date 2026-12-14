from unittest.mock import MagicMock

import pytest
import redis

from fastapi.testclient import TestClient

from app.main import app
from app.security import abuse


TOKEN = "test-owner-token-" + "c" * 48

ENDPOINTS = [
    (
        "/api/v1/repairs",
        {"case_id": "buggy_cart"},
        "repairs"
    ),
    (
        "/api/v1/tasks/analyze",
        {"issue": "Investigate application errors"},
        "analysis"
    ),
    (
        "/api/v1/tasks/github-issue",
        {"issue_url": "https://github.com/user/repo/issues/42"},
        "analysis"
    )
]


@pytest.fixture
def setup(monkeypatch):
    monkeypatch.setenv("GITPILOT_OWNER_TOKEN", TOKEN)
    monkeypatch.setenv("GITPILOT_REPAIR_LIMIT", "10")
    monkeypatch.setenv("GITPILOT_ANALYSIS_LIMIT", "3")

    redis_client = MagicMock()

    monkeypatch.setattr(
        abuse.redis.Redis,
        "from_url",
        lambda *args, **kwargs: redis_client
    )

    operations = []

    for target in [
        "app.api.repairs.submit_repair",
        "app.api.tasks.workflow.invoke",
        "app.api.tasks.fetch_issue"
    ]:
        operation = MagicMock()
        monkeypatch.setattr(target, operation)
        operations.append(operation)

    with TestClient(app) as client:
        yield client, redis_client, operations


@pytest.mark.parametrize("path,payload,action", ENDPOINTS)
def test_unauthorized_before_admission(
    setup, path, payload, action
):
    client, redis_client, operations = setup

    response = client.post(path, json=payload)

    assert response.status_code == 401
    redis_client.eval.assert_not_called()

    for operation in operations:
        operation.assert_not_called()


@pytest.mark.parametrize("path,payload,action", ENDPOINTS)
def test_rate_limit_blocks_execution(
    setup, path, payload, action
):
    client, redis_client, operations = setup

    redis_client.eval.return_value = [0, 120]

    response = client.post(
        path,
        json=payload,
        headers={"Authorization": f"Bearer {TOKEN}"}
    )

    assert response.status_code == 429
    assert response.headers["Retry-After"] == "120"

    redis_client.eval.assert_called_once_with(
        abuse.RATE_LIMIT_SCRIPT,
        1,
        f"gitpilot:api:owner:{action}",
        10 if action == "repairs" else 3,
        600
    )

    for operation in operations:
        operation.assert_not_called()


@pytest.mark.parametrize("path,payload,action", ENDPOINTS)
def test_redis_failure_blocks_execution(
    setup, path, payload, action
):
    client, redis_client, operations = setup

    redis_client.eval.side_effect = (
        redis.exceptions.ConnectionError()
    )

    response = client.post(
        path,
        json=payload,
        headers={"Authorization": f"Bearer {TOKEN}"}
    )

    assert response.status_code == 503

    for operation in operations:
        operation.assert_not_called()


def test_read_only_endpoint_uses_no_budget(setup):
    client, redis_client, operations = setup

    response = client.get(
        "/api/v1/repairs/cases",
        headers={"Authorization": f"Bearer {TOKEN}"}
    )

    assert response.status_code == 200
    redis_client.eval.assert_not_called()
