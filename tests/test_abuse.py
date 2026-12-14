from unittest.mock import MagicMock

import pytest
import redis

from fastapi import HTTPException

from app.security import abuse


@pytest.fixture
def redis_client(monkeypatch):
    client = MagicMock()

    monkeypatch.setattr(
        abuse.redis.Redis,
        "from_url",
        lambda *args, **kwargs: client
    )

    return client


def test_request_allowed(redis_client):
    redis_client.eval.return_value = [1, 600]

    abuse.consume_budget("repairs", 10)

    redis_client.eval.assert_called_once()
    redis_client.close.assert_called_once()


def test_request_limit_exceeded(redis_client):
    redis_client.eval.return_value = [0, 120]

    with pytest.raises(HTTPException) as exc:
        abuse.consume_budget("repairs", 10)

    assert exc.value.status_code == 429
    assert exc.value.headers["Retry-After"] == "120"


def test_redis_unavailable(redis_client):
    redis_client.eval.side_effect = (
        redis.exceptions.ConnectionError()
    )

    with pytest.raises(HTTPException) as exc:
        abuse.consume_budget("repairs", 10)

    assert exc.value.status_code == 503
    redis_client.close.assert_called_once()


def test_repair_budget(monkeypatch):
    monkeypatch.delenv(
        "GITPILOT_REPAIR_LIMIT",
        raising=False
    )

    consume = MagicMock()

    monkeypatch.setattr(
        abuse, "consume_budget", consume
    )

    abuse.require_repair_budget({"role": "owner"})

    consume.assert_called_once_with("repairs", 10)


def test_analysis_budget(monkeypatch):
    monkeypatch.delenv(
        "GITPILOT_ANALYSIS_LIMIT",
        raising=False
    )

    consume = MagicMock()

    monkeypatch.setattr(
        abuse, "consume_budget", consume
    )

    abuse.require_analysis_budget({"role": "owner"})

    consume.assert_called_once_with("analysis", 3)


def test_invalid_configuration(monkeypatch):
    monkeypatch.setenv(
        "GITPILOT_REPAIR_LIMIT", "0"
    )

    with pytest.raises(HTTPException) as exc:
        abuse.require_repair_budget({"role": "owner"})

    assert exc.value.status_code == 503
