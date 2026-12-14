from unittest.mock import MagicMock

import pytest
from google.genai import errors

from app.services import llm


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("GEMINI_RPM_LIMIT", "0")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_MODEL", "test-model")
    monkeypatch.delenv("GEMINI_FALLBACK_MODEL", raising=False)

    mock_client = MagicMock()

    monkeypatch.setattr(
        llm.genai, "Client",
        lambda **kwargs: mock_client
    )

    monkeypatch.setattr(
        llm.time, "sleep", MagicMock()
    )

    return mock_client


def api_error(code):
    error_type = (
        errors.ClientError
        if code < 500
        else errors.ServerError
    )

    return error_type(
        code,
        {"error": {
            "code": code,
            "message": "Simulated failure"
        }}
    )


def test_rate_limit_retry(client):
    client.models.generate_content.side_effect = [
        api_error(429),
        MagicMock(text="SUCCESS")
    ]

    assert llm.generate_response("test") == "SUCCESS"
    assert client.models.generate_content.call_count == 2
    llm.time.sleep.assert_called_once()


def test_service_unavailable_retry(client):
    client.models.generate_content.side_effect = [
        api_error(503),
        MagicMock(text="SUCCESS")
    ]

    assert llm.generate_response("test") == "SUCCESS"
    assert client.models.generate_content.call_count == 2


def test_permanent_error_not_retried(client):
    client.models.generate_content.side_effect = api_error(400)

    with pytest.raises(errors.APIError) as exc:
        llm.generate_response("test")

    assert exc.value.code == 400
    assert client.models.generate_content.call_count == 1
    llm.time.sleep.assert_not_called()


def test_rate_limit_retry_exhaustion(client):
    client.models.generate_content.side_effect = api_error(429)

    with pytest.raises(errors.APIError) as exc:
        llm.generate_response("test")

    assert exc.value.code == 429
    assert client.models.generate_content.call_count == 3
    assert llm.time.sleep.call_count == 2


def test_client_closed_after_failure(client):
    client.models.generate_content.side_effect = api_error(403)

    with pytest.raises(errors.APIError):
        llm.generate_response("test")

    client.close.assert_called_once()


def test_fallback_model(client, monkeypatch):
    monkeypatch.setenv(
        "GEMINI_FALLBACK_MODEL", "fallback-model"
    )

    client.models.generate_content.side_effect = [
        api_error(503),
        api_error(503),
        api_error(503),
        MagicMock(text="SUCCESS")
    ]

    assert llm.generate_response("test") == "SUCCESS"

    assert client.models.generate_content.call_count == 4

    assert (
        client.models.generate_content.call_args.kwargs["model"]
        == "fallback-model"
    )
