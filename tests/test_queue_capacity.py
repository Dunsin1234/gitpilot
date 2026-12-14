from unittest.mock import MagicMock

import pytest

from sqlalchemy.exc import OperationalError

from app.services import task_store as store


def test_capacity_available(monkeypatch):
    monkeypatch.setenv("GITPILOT_QUEUE_CAPACITY", "10")

    db = MagicMock()
    db.scalar.return_value = 9

    store.enforce_queue_capacity(db)

    assert db.execute.call_count == 3
    db.scalar.assert_called_once()


def test_capacity_exceeded(monkeypatch):
    monkeypatch.setenv("GITPILOT_QUEUE_CAPACITY", "10")

    db = MagicMock()
    db.scalar.return_value = 10

    with pytest.raises(store.QueueCapacityExceeded):
        store.enforce_queue_capacity(db)


@pytest.mark.parametrize("value", ["0", "-1", "invalid"])
def test_invalid_capacity(monkeypatch, value):
    monkeypatch.setenv("GITPILOT_QUEUE_CAPACITY", value)

    db = MagicMock()

    with pytest.raises(store.QueueAdmissionUnavailable):
        store.enforce_queue_capacity(db)

    db.execute.assert_not_called()


def test_database_failure(monkeypatch):
    monkeypatch.setenv("GITPILOT_QUEUE_CAPACITY", "10")

    db = MagicMock()

    db.execute.side_effect = OperationalError(
        "SELECT",
        {},
        Exception("Database unavailable")
    )

    with pytest.raises(store.QueueAdmissionUnavailable):
        store.enforce_queue_capacity(db)


def test_queue_full_api(authenticated_client, monkeypatch):

    submit = MagicMock(
        side_effect=store.QueueCapacityExceeded()
    )

    monkeypatch.setattr(
        "app.api.repairs.submit_repair",
        submit
    )

    response = authenticated_client.post(
        "/api/v1/repairs",
        json={"case_id": "buggy_cart"}
    )

    assert response.status_code == 503
    assert response.headers["Retry-After"] == "10"


def test_admission_unavailable_api(
    authenticated_client, monkeypatch
):
    monkeypatch.setattr(
        "app.api.repairs.submit_repair",
        MagicMock(
            side_effect=store.QueueAdmissionUnavailable()
        )
    )

    response = authenticated_client.post(
        "/api/v1/repairs",
        json={"case_id": "buggy_cart"}
    )

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "Queue admission service unavailable"
    )
