import re
import json
import time

from pathlib import Path
from statistics import mean, median

from app.services.sandbox import run_in_sandbox

from app.workflows.repair import repair_workflow

from benchmarks.repair_cases import CASES


def count_tests(output):

    match = re.search(
        r"Ran (\d+) tests?",
        output
    )

    return int(match.group(1)) if match else 0


def evaluate_case(case):

    print("\n" + "=" * 60)
    print("BENCHMARK:", case["name"])
    print("=" * 60)

    baseline = run_in_sandbox(
        case["source"],
        case["tests"]
    )

    baseline_count = count_tests(
        baseline["output"]
    )

    if (
        baseline["status"] != "failed"
        or baseline["exit_code"] != 1
        or baseline_count != case["test_count"]
    ):
        return {
            "name": case["name"],
            "status": "invalid_baseline",
            "success": False,
            "attempts": 0,
            "latency": 0,
            "baseline_output": baseline["output"]
        }

    start = time.perf_counter()

    try:

        result = repair_workflow.invoke(
            {
                "issue": case["issue"],

                "editable_files": {
                    case["path"]: case["source"]
                },

                "repository_context": {
                    "files": [
                        {
                            "path": case["path"],
                            "content": case["source"],
                            "truncated": False
                        }
                    ]
                },

                "target_file": case["path"],
                "test_code": case["tests"],
                "attempt": 0,
                "status": "running"
            },
            config={"recursion_limit": 30}
        )

        latency = time.perf_counter() - start

        test_result = result.get("test_result", {})

        output = test_result.get("output", "")

        executed = count_tests(output)

        success = (
            result.get("status")
                == "awaiting_human_review"
            and result.get("tests_passed") is True
            and test_result.get("exit_code") == 0
            and executed == case["test_count"]
            and re.search(r"^OK$", output, re.MULTILINE)
            is not None
        )

        return {
            "name": case["name"],
            "status": result["status"],
            "success": success,
            "attempts": result["attempt"],
            "latency": round(latency, 3),
            "tests_executed": executed,
            "patch": result.get("patch", ""),
            "test_output": output
        }

    except Exception as error:

        return {
            "name": case["name"],
            "status": "execution_error",
            "success": False,
            "attempts": None,
            "latency": round(
                time.perf_counter() - start, 3
            ),
            "error": type(error).__name__
        }


def benchmark():

    results = []

    for case in CASES:

        try:
            result = evaluate_case(case)

        except Exception as error:
            result = {
                "name": case["name"],
                "status": "infrastructure_error",
                "success": False,
                "attempts": None,
                "latency": None,
                "error": type(error).__name__
            }

        results.append(result)

        print("\nResult:", result["status"])
        print("Success:", result["success"])
        print("Attempts:", result["attempts"])
        print("Latency:", result["latency"])

    total = len(results)

    successes = [
        result for result in results
        if result["success"]
    ]

    first_attempt = [
        result for result in successes
        if result["attempts"] == 1
    ]

    successful_attempts = [
        result["attempts"]
        for result in successes
    ]

    latencies = [
        result["latency"]
        for result in results
        if result["latency"] is not None
        and result["status"] != "invalid_baseline"
    ]

    print("\n" + "=" * 60)
    print("DEVPILOT AUTONOMOUS REPAIR BENCHMARK")
    print("=" * 60)

    print(f"Problems evaluated: {total}")
    print(f"Successfully resolved: {len(successes)}")

    print(
        f"Resolution rate: "
        f"{len(successes) / total:.2%}"
    )

    print(
        f"First-attempt success rate: "
        f"{len(first_attempt) / total:.2%}"
    )

    if successful_attempts:
        print(
            f"Average successful repair attempts: "
            f"{mean(successful_attempts):.2f}"
        )

    if latencies:
        print(
            f"Median repair latency: "
            f"{median(latencies):.2f}s"
        )

    print("\nINDIVIDUAL RESULTS")

    for result in results:
        print(
            f"{result['name']}: "
            f"{result['status']} | "
            f"Attempts: {result['attempts']} | "
            f"Latency: {result['latency']}s"
        )

    destination = Path(
        ".cache/repair_benchmark.json"
    )

    destination.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    destination.write_text(
        json.dumps(results, indent=2),
        encoding="utf-8"
    )

    print(f"\nResults saved to {destination}")


if __name__ == "__main__":
    benchmark()
