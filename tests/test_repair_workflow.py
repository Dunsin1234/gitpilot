import pytest

from unittest.mock import patch

from app.workflows.repair import (
    build_repair_workflow
)


@pytest.mark.parametrize("outcomes,attempts,status", [
    ([True], 1, "awaiting_human_review"),
    ([False, True], 2, "awaiting_human_review"),
    ([False, False, False], 3, "failed")
])
def test_repair_loop(outcomes, attempts, status):

    initial_state = {
        "issue": "Incorrect shopping cart total",
        "editable_files": {
            "cart.py": "return total + 10"
        },
        "target_file": "cart.py",
        "test_code": "Regression tests",
        "attempt": 0
    }

    candidate = {
        "patch": "Proposed change",
        "updated_files": {
            "cart.py": "return total"
        },
        "modified_files": ["cart.py"]
    }

    test_results = [
        {
            "tests_passed": passed,
            "test_result": {
                "passed": passed,
                "status": (
                    "passed" if passed else "failed"
                ),
                "output": "Mock test result"
            }
        }
        for passed in outcomes
    ]

    with (
        patch(
            "app.workflows.repair.analysis_agent",
            return_value={"analysis": "Extra charge"}
        ),
        patch(
            "app.workflows.repair.planning_agent",
            return_value={"plan": "Correct total"}
        ),
        patch(
            "app.workflows.repair.coding_agent",
            return_value=candidate
        ) as coding,
        patch(
            "app.workflows.repair.testing_agent",
            side_effect=test_results
        ) as testing,
        patch(
            "app.workflows.repair.debugging_agent",
            return_value={
                "debug_feedback": "Revise implementation"
            }
        ) as debugging,
        patch(
            "app.workflows.repair.review_agent",
            return_value={
                "review": "Review complete",
                "status": "awaiting_human_review"
            }
        ) as review
    ):

        workflow = build_repair_workflow()

        result = workflow.invoke(
            initial_state,
            config={"recursion_limit": 30}
        )

    assert result["attempt"] == attempts
    assert result["status"] == status

    assert coding.call_count == attempts
    assert testing.call_count == attempts
    assert debugging.call_count == attempts - 1

    assert review.call_count == (
        1 if outcomes[-1] else 0
    )

    if attempts > 1:
        second_input = coding.call_args_list[1].args[0]

        assert "Revise implementation" in (
            second_input["plan"]
        )

    assert result["editable_files"]["cart.py"] == (
        "return total + 10"
    )
