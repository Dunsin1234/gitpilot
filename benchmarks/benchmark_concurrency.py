import os
import time
import json
import httpx

from pathlib import Path
from statistics import median
from datetime import datetime


BASE_URL = "http://127.0.0.1:8001/api/v1/repairs"

CASES = [
    "buggy_cart",
    "binary_search",
    "deduplicate",
    "intervals",
    "statistics_utils"
]

TERMINAL_STATES = {
    "awaiting_human_review",
    "failed"
}


def submit(client, case_id):

    start = time.perf_counter()

    response = client.post(
        BASE_URL,
        json={"case_id": case_id}
    )

    response.raise_for_status()

    if response.status_code != 202:
        raise RuntimeError("Expected HTTP 202")

    task_id = response.json()["task_id"]

    latency = time.perf_counter() - start

    print(
        f"Submitted {case_id}: "
        f"{latency * 1000:.2f}ms",
        flush=True
    )

    return {
        "case_id": case_id,
        "task_id": task_id,
        "submission_latency": latency
    }


def wait_for_tasks(client, jobs, timeout=240):

    pending = {
        job["task_id"]: job
        for job in jobs
    }

    completed = []

    deadline = time.monotonic() + timeout

    while pending:

        if time.monotonic() >= deadline:
            raise TimeoutError(
                f"Unfinished tasks: {list(pending)}"
            )

        for task_id, job in list(pending.items()):

            response = client.get(
                f"{BASE_URL}/{task_id}"
            )

            response.raise_for_status()

            task = response.json()

            if task["status"] not in TERMINAL_STATES:
                continue

            result = task.get("result") or {}

            record = {
                **job,
                "status": task["status"],
                "worker_pid": result.get("worker_pid"),
                "execution_time": result.get("execution_time"),
                "tests_passed": result.get("tests_passed", False),
                "tests_executed": result.get("tests_executed", 0),
                "created_at": task["created_at"],
                "started_at": task["started_at"],
                "finished_at": task["finished_at"]
            }

            completed.append(record)

            del pending[task_id]

            print(
                f"Completed {job['case_id']} | "
                f"{task['status']} | "
                f"Worker: {record['worker_pid']}",
                flush=True
            )

        if pending:
            time.sleep(0.5)

    return completed


def run_benchmark(client, concurrent):

    mode = "CONCURRENT" if concurrent else "SEQUENTIAL"

    print("\n" + "=" * 60)
    print(mode, "BENCHMARK")
    print("=" * 60)

    start = time.perf_counter()

    results = []

    if concurrent:

        jobs = [
            submit(client, case_id)
            for case_id in CASES
        ]

        results = wait_for_tasks(client, jobs)

    else:

        for case_id in CASES:

            job = submit(client, case_id)

            results.extend(
                wait_for_tasks(client, [job])
            )

    elapsed = time.perf_counter() - start

    successful = sum(
        r["status"] == "awaiting_human_review"
        and r["tests_passed"]
        and r["tests_executed"] == 6
        for r in results
    )

    workers = sorted({
        r["worker_pid"]
        for r in results
        if r["worker_pid"] is not None
    })

    overlapping_pairs = 0

    for i, first in enumerate(results):
        for second in results[i + 1:]:

            if (
                first["worker_pid"] is None
                or second["worker_pid"] is None
                or first["worker_pid"] == second["worker_pid"]
                or not first["started_at"]
                or not second["started_at"]
            ):
                continue

            first_start = datetime.fromisoformat(
                first["started_at"]
            )

            first_end = datetime.fromisoformat(
                first["finished_at"]
            )

            second_start = datetime.fromisoformat(
                second["started_at"]
            )

            second_end = datetime.fromisoformat(
                second["finished_at"]
            )

            if max(first_start, second_start) < min(
                first_end, second_end
            ):
                overlapping_pairs += 1

    summary = {
        "mode": mode,
        "total_time": elapsed,
        "successful": successful,
        "total_tasks": len(results),
        "throughput": successful / elapsed,
        "median_submission_ms": median(
            r["submission_latency"] * 1000
            for r in results
        ),
        "workers": workers,
        "overlapping_task_pairs": overlapping_pairs,
        "results": results
    }

    print(f"\nTotal completion time: {elapsed:.2f}s")
    print(f"Successful repairs: {successful}/{len(results)}")
    print(f"Worker processes: {workers}")
    print(f"Overlapping task pairs: {overlapping_pairs}")

    return summary


def owner_client():
    # Use only a process-local credential. Never put it in URLs or result data.
    token = os.environ.get("GITPILOT_OWNER_TOKEN", "")
    if len(token) < 32 or not token.isascii() or not token.isprintable() or " " in token:
        raise SystemExit("Set a valid GITPILOT_OWNER_TOKEN before running this benchmark.")

    return httpx.Client(
        headers={"Authorization": f"Bearer {token}"},
        timeout=30,
        trust_env=False,
        follow_redirects=False,
    )


def main():

    with owner_client() as client:

        sequential = run_benchmark(
            client,
            concurrent=False
        )

        concurrent = run_benchmark(
            client,
            concurrent=True
        )

    print("\n" + "=" * 60)
    print("GITPILOT CONCURRENCY BENCHMARK")
    print("=" * 60)

    seq_time = sequential["total_time"]
    con_time = concurrent["total_time"]

    print(f"Sequential time: {seq_time:.2f}s")
    print(f"Concurrent time: {con_time:.2f}s")

    if (
        sequential["successful"] == len(CASES)
        and concurrent["successful"] == len(CASES)
    ):

        speedup = seq_time / con_time

        reduction = (
            (seq_time - con_time) / seq_time
        ) * 100

        print(f"Parallel speedup: {speedup:.2f}x")
        print(f"Completion time reduction: {reduction:.2f}%")

    else:
        print("Speedup withheld: not all repairs succeeded.")

    print(
        f"Sequential throughput: "
        f"{sequential['throughput']:.4f} repairs/s"
    )

    print(
        f"Concurrent throughput: "
        f"{concurrent['throughput']:.4f} repairs/s"
    )

    print(
        f"Median API submission latency: "
        f"{concurrent['median_submission_ms']:.2f}ms"
    )

    print(
        "Concurrent workers:",
        concurrent["workers"]
    )

    print(
        "Overlapping task pairs:",
        concurrent["overlapping_task_pairs"]
    )

    destination = Path(
        ".cache/concurrency_benchmark.json"
    )

    destination.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    destination.write_text(
        json.dumps({
            "sequential": sequential,
            "concurrent": concurrent
        }, indent=2),
        encoding="utf-8"
    )

    print(f"\nResults saved to {destination}")


if __name__ == "__main__":
    main()
