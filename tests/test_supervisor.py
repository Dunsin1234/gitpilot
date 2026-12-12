import pytest

from app.agents.supervisor import (
    route_after_coding,
    route_after_testing
)


@pytest.mark.parametrize("attempt,error,expected", [
    (1, "", "testing"),
    (1, "Invalid patch", "debugging"),
    (3, "Invalid patch", "failed")
])
def test_coding_routes(attempt, error, expected):

    state = {
        "attempt": attempt,
        "patch_error": error
    }

    assert route_after_coding(state) == expected


@pytest.mark.parametrize("attempt,status,passed,expected", [
    (1, "passed", True, "review"),
    (1, "failed", False, "debugging"),
    (3, "failed", False, "failed"),
    (1, "timeout", False, "failed"),
    (1, "output_limit", False, "failed"),
    (1, "infrastructure_error", False, "failed")
])
def test_testing_routes(
    attempt, status, passed, expected
):

    state = {
        "attempt": attempt,
        "test_result": {
            "status": status,
            "passed": passed
        }
    }

    assert route_after_testing(state) == expected
