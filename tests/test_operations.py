import pytest

from uuid import uuid4
from types import SimpleNamespace
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app

from app.services.recovery import (
    redispatch_task,
    abandon_task
)


client = TestClient(app)


@pytest.mark.parametrize("healthy,expected", [
    (True, 200),
    (False, 503)
])
def test_readiness(healthy, expected):

    result = {
        "status": "ready" if healthy else "degraded",
        "services": {}
    }

    with patch(
        "app.api.monitoring.check_dependencies",
        return_value=result
    ):
        response = client.get("/ready")

    assert response.status_code == expected


def test_metrics():

    metrics = {
        "total_tasks": 10,
        "successful_tasks": 8
    }

    with patch(
        "app.api.monitoring.get_system_metrics",
        return_value=metrics
    ):
        response = client.get(
            "/api/v1/system/metrics"
        )

    assert response.status_code == 200
    assert response.json() == metrics


def test_redispatch_queued_task():

    task_id = uuid4()

    task = SimpleNamespace(
        id=task_id,
        status="queued"
    )

    with (
        patch(
            "app.services.recovery.get_task",
            return_value=task
        ),
        patch(
            "app.workers.tasks.execute_repair.apply_async"
        ) as publish
    ):

        result = redispatch_task(str(task_id))

    assert result == str(task_id)

    publish.assert_called_once_with(
        args=[str(task_id)],
        task_id=str(task_id),
        queue="repairs",
        retry=False
    )


def test_cannot_redispatch_running_task():

    task = SimpleNamespace(status="running")

    with patch(
        "app.services.recovery.get_task",
        return_value=task
    ):

        with pytest.raises(ValueError):
            redispatch_task(str(uuid4()))


def test_abandon_requires_confirmation():

    with pytest.raises(ValueError):
        abandon_task(
            str(uuid4()),
            confirmed=False
        )


def test_stalled_threshold_validation():

    response = client.get(
        "/api/v1/system/stalled?minutes=0"
    )

    assert response.status_code == 422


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
