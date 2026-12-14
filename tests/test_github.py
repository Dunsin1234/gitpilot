import pytest

from unittest.mock import patch
from fastapi.testclient import TestClient

from app.main import app
from app.services.github import parse_issue_url


client = TestClient(app)


def test_valid_issue_url():
    result = parse_issue_url(
        "https://github.com/pallets/itsdangerous/issues/42"
    )

    assert result == ("pallets", "itsdangerous", 42)


@pytest.mark.parametrize("url", [
    "https://google.com/issues/42",
    "https://github.com/user/repo",
    "https://github.com/user/repo/pull/42",
    "https://github.com/user/repo/issues/abc",
    "https://github.com/user/repo/issues/0"
])
def test_invalid_issue_url(url):
    with pytest.raises(ValueError):
        parse_issue_url(url)


def test_invalid_repository_request():
    response = client.post(
        "/api/v1/tasks/analyze",
        json={
            "issue": "Investigate application errors",
            "repository_url": "https://example.com/repo"
        }
    )

    assert response.status_code == 400


def test_github_issue_endpoint():

    issue = {
        "repository_url": "https://github.com/user/repo",
        "number": 42,
        "title": "Application error",
        "description": "Application crashes on startup",
        "state": "open",
        "labels": ["bug"],
        "comments": []
    }

    result = {
        "issue": "Application error",
        "analysis": "Startup configuration problem",
        "plan": "Validate configuration",
        "repository_context": {
            "repository_url":
                "https://github.com/user/repo.git",
            "commit": "abc123",
            "files": [
                {"path": "app/main.py"}
            ]
        }
    }

    with patch(
        "app.api.tasks.fetch_issue",
        return_value=issue
    ), patch(
        "app.api.tasks.workflow.invoke",
        return_value=result
    ) as mock_workflow:

        response = client.post(
            "/api/v1/tasks/github-issue",
            json={
                "issue_url":
                    "https://github.com/user/repo/issues/42"
            }
        )

    assert response.status_code == 200
    assert response.json()["commit"] == "abc123"
    assert response.json()["selected_files"] == [
        "app/main.py"
    ]

    payload = mock_workflow.call_args.args[0]

    assert payload["repository_url"] == (
        issue["repository_url"]
    )

    assert "Application crashes" in payload["issue"]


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
