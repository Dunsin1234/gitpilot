MAX_ATTEMPTS = 3


def route_after_coding(state: dict) -> str:

    if state.get("patch_error"):

        if state["attempt"] >= MAX_ATTEMPTS:
            return "failed"

        return "debugging"

    return "testing"


def route_after_testing(state: dict) -> str:

    result = state["test_result"]

    if result["passed"]:
        return "review"

    if result["status"] in {
        "timeout",
        "output_limit",
        "infrastructure_error"
    }:
        return "failed"

    if state["attempt"] >= MAX_ATTEMPTS:
        return "failed"

    return "debugging"


def failure_node(state: dict) -> dict:

    print(
        "\n[Supervisor] Repair unsuccessful.",
        flush=True
    )

    return {"status": "failed"}
