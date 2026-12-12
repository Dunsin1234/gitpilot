from app.services.sandbox import run_in_sandbox


def testing_agent(state: dict) -> dict:

    print(
        "\n[Testing Agent] Running regression tests...",
        flush=True
    )

    target = state["target_file"]

    source = state["updated_files"][target]

    result = run_in_sandbox(
        source,
        state["test_code"]
    )

    print(
        f"[Testing Agent] Status: {result['status']}",
        flush=True
    )

    return {
        "test_result": result,
        "tests_passed": result["passed"]
    }
