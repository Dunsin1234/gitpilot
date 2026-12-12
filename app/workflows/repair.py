import subprocess

from pathlib import Path
from typing import TypedDict

from langgraph.graph import StateGraph, START, END

from app.agents.analysis import analysis_agent
from app.agents.planning import planning_agent
from app.agents.coding import coding_agent
from app.agents.testing import testing_agent
from app.agents.debugging import debugging_agent
from app.agents.review import review_agent

from app.agents.supervisor import (
    MAX_ATTEMPTS,
    route_after_coding,
    route_after_testing,
    failure_node
)


class RepairState(TypedDict, total=False):

    issue: str
    repository_context: dict

    analysis: str
    plan: str

    editable_files: dict[str, str]
    updated_files: dict[str, str]

    target_file: str
    test_code: str

    edits: list[dict]
    patch: str
    modified_files: list[str]
    patch_error: str

    attempt: int

    test_result: dict
    tests_passed: bool

    debug_feedback: str
    review: str
    status: str


def coding_node(state: RepairState) -> dict:

    attempt = state.get("attempt", 0) + 1

    print(
        f"\n[Supervisor] Repair attempt "
        f"{attempt}/{MAX_ATTEMPTS}",
        flush=True
    )

    coding_input = dict(state)

    feedback = state.get("debug_feedback", "")

    if feedback:

        coding_input["plan"] = (
            state["plan"]
            + "\n\nFeedback from previous attempt:\n"
            + feedback
        )

    try:

        result = coding_agent(coding_input)

        return {
            **result,
            "attempt": attempt,
            "patch_error": "",
            "test_result": {},
            "tests_passed": False,
            "status": "testing"
        }

    except ValueError as e:

        print(
            f"[Supervisor] Patch rejected: {e}",
            flush=True
        )

        return {
            "attempt": attempt,
            "patch_error": str(e),
            "patch": "",
            "edits": [],
            "updated_files": {},
            "modified_files": [],
            "test_result": {},
            "tests_passed": False,
            "status": "patch_rejected"
        }


def testing_node(state: RepairState) -> dict:

    try:

        return testing_agent(state)

    except (
        subprocess.SubprocessError,
        OSError,
        RuntimeError,
        ValueError
    ) as e:

        return {
            "tests_passed": False,
            "test_result": {
                "status": "infrastructure_error",
                "passed": False,
                "output": str(e),
                "exit_code": None
            }
        }


def build_repair_workflow():

    builder = StateGraph(RepairState)

    builder.add_node(
        "analysis", analysis_agent
    )

    builder.add_node(
        "planning", planning_agent
    )

    builder.add_node(
        "coding", coding_node
    )

    builder.add_node(
        "testing", testing_node
    )

    builder.add_node(
        "debugging", debugging_agent
    )

    builder.add_node(
        "review", review_agent
    )

    builder.add_node(
        "failed", failure_node
    )

    builder.add_edge(START, "analysis")

    builder.add_edge("analysis", "planning")

    builder.add_edge("planning", "coding")

    builder.add_conditional_edges(
        "coding",
        route_after_coding,
        {
            "testing": "testing",
            "debugging": "debugging",
            "failed": "failed"
        }
    )

    builder.add_conditional_edges(
        "testing",
        route_after_testing,
        {
            "review": "review",
            "debugging": "debugging",
            "failed": "failed"
        }
    )

    builder.add_edge("debugging", "coding")

    builder.add_edge("review", END)

    builder.add_edge("failed", END)

    return builder.compile()


repair_workflow = build_repair_workflow()


if __name__ == "__main__":

    target = "examples/buggy_cart.py"

    source = Path(target).read_text(
        encoding="utf-8"
    )

    tests = Path(
        "examples/cart_checks.py"
    ).read_text(encoding="utf-8")

    issue = (
        "The shopping cart total includes an "
        "unexpected additional charge of $10. "
        "An empty cart should return zero, "
        "and a nonempty cart should return "
        "the sum of its item prices."
    )

    result = repair_workflow.invoke(
        {
            "issue": issue,

            "editable_files": {
                target: source
            },

            "repository_context": {
                "files": [
                    {
                        "path": target,
                        "content": source,
                        "truncated": False
                    }
                ]
            },

            "target_file": target,
            "test_code": tests,
            "attempt": 0,
            "status": "running"
        },
        config={"recursion_limit": 30}
    )

    print("\n" + "=" * 60)
    print("DEVPILOT REPAIR RESULTS")
    print("=" * 60)

    print("Status:", result["status"])
    print("Attempts:", result["attempt"])
    print("Tests passed:", result.get("tests_passed"))

    print("\n--- PROPOSED PATCH ---")
    print(result.get("patch") or "No valid patch")

    print("\n--- TEST RESULTS ---")
    print(
        result.get("test_result", {}).get(
            "output", "No tests executed"
        )
    )

    print("\n--- PATCH ERROR ---")
    print(result.get("patch_error") or "None")

    print("\n--- CODE REVIEW ---")
    print(result.get("review", "Review not reached"))

    print("\nOriginal source remains unchanged.")

    if result["status"] != "awaiting_human_review":
        print("Repair failed. Do not apply the patch.")
