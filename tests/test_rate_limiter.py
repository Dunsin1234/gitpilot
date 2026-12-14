from unittest.mock import MagicMock

import pytest
import redis

from app.services import rate_limiter as rl


def test_atomic_request_admission():
    client = MagicMock()
    client.set.return_value = True

    rl.acquire_slot(client, 12)

    client.set.assert_called_once_with(
        "devpilot:gemini:request-slot",
        "reserved",
        nx=True,
        px=5100
    )


def test_waits_for_existing_slot(monkeypatch):
    client = MagicMock()

    client.set.side_effect = [None, True]
    client.pttl.return_value = 3000

    sleep = MagicMock()

    monkeypatch.setattr(rl.time, "sleep", sleep)

    rl.acquire_slot(client, 12)

    assert client.set.call_count == 2
    sleep.assert_called_once()


def test_wait_timeout():
    client = MagicMock()
    client.set.return_value = None

    with pytest.raises(rl.RateLimitTimeout):
        rl.acquire_slot(client, 12, max_wait=0)


def test_disabled_limiter(monkeypatch):
    monkeypatch.setenv("GEMINI_RPM_LIMIT", "0")

    factory = MagicMock()

    monkeypatch.setattr(
        rl.redis.Redis, "from_url", factory
    )

    rl.wait_for_permit()

    factory.assert_not_called()


def test_redis_failure(monkeypatch):
    monkeypatch.setenv("GEMINI_RPM_LIMIT", "12")

    client = MagicMock()

    client.set.side_effect = (
        redis.exceptions.ConnectionError()
    )

    monkeypatch.setattr(
        rl.redis.Redis,
        "from_url",
        lambda *args, **kwargs: client
    )

    with pytest.raises(rl.RateLimiterUnavailable):
        rl.wait_for_permit()

    client.close.assert_called_once()
