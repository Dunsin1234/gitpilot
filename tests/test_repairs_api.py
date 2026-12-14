from uuid import uuid4
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.services.repair_jobs import (
    UnknownRepairCase,
    DispatchUncertain
)

client = TestClient(app)
BASE = "/api/v1/repairs"


def test_available_cases():
    response = client.get(f"{BASE}/cases")
    assert response.status_code == 200
    assert len(response.json()) == 5


def test_submit_repair():
    task_id = str(uuid4())

    with patch(
        "app.api.repairs.submit_repair",
        return_value=task_id
    ) as submit:

        response = client.post(
            BASE,
            json={"case_id": "buggy_cart"}
        )

    assert response.status_code == 202
    assert response.json()["task_id"] == task_id
    assert response.headers["location"] == f"{BASE}/{task_id}"
    submit.assert_called_once_with("buggy_cart")


def test_unknown_case():
    with patch(
        "app.api.repairs.submit_repair",
        side_effect=UnknownRepairCase("Unknown case")
    ):
        response = client.post(
            BASE,
            json={"case_id": "invalid_case"}
        )

    assert response.status_code == 404


def test_dispatch_uncertain():
    task_id = str(uuid4())

    with patch(
        "app.api.repairs.submit_repair",
        side_effect=DispatchUncertain(task_id)
    ):
        response = client.post(
            BASE,
            json={"case_id": "buggy_cart"}
        )

    assert response.status_code == 503
    assert response.json()["detail"]["task_id"] == task_id


def test_invalid_request():
    response = client.post(
        BASE,
        json={"case_id": ""}
    )
    assert response.status_code == 422


def test_missing_task():
    with patch(
        "app.api.repairs.get_task",
        return_value=None
    ):
        response = client.get(f"{BASE}/{uuid4()}")

    assert response.status_code == 404


def test_invalid_task_id():
    response = client.get(f"{BASE}/not-a-uuid")
    assert response.status_code == 422


def test_repair_history():
    with patch(
        "app.api.repairs.list_tasks",
        return_value=[]
    ) as history:
        response = client.get(f"{BASE}?limit=10")

    assert response.status_code == 200
    assert response.json() == []
    history.assert_called_once_with(10)


def test_invalid_history_limit():
    response = client.get(f"{BASE}?limit=101")
    assert response.status_code == 422


def test_task_events():
    with (
        patch(
            "app.api.repairs.get_task",
            return_value=object()
        ),
        patch(
            "app.api.repairs.get_task_events",
            return_value=[]
        )
    ):
        response = client.get(f"{BASE}/{uuid4()}/events")

    assert response.status_code == 200
    assert response.json() == []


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
