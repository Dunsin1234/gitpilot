import os
import re
import time

from google.genai import errors as genai_errors

from app.workers.celery_app import celery_app

from app.services.task_store import (
    get_task,
    transition_task
)

from app.services.repair_jobs import get_case


@celery_app.task(name="devpilot.execute_repair")
def execute_repair(task_id: str):

    claimed = transition_task(
        task_id,
        "queued",
        "running",
        message=f"Claimed by worker PID {os.getpid()}"
    )

    if not claimed:

        print(
            f"[Worker] Skipping duplicate task {task_id}",
            flush=True
        )

        return {"status": "skipped"}

    print(
        f"[Worker {os.getpid()}] Processing {task_id}",
        flush=True
    )

    start = time.perf_counter()

    try:

        from app.workflows.repair import repair_workflow

        task = get_task(task_id)

        case = get_case(
            task.payload["case_id"]
        )

        result = repair_workflow.invoke(
            {
                "issue": task.issue,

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

        test_result = result.get("test_result", {})
        output = test_result.get("output", "")

        match = re.search(
            r"Ran (\d+) tests?",
            output
        )

        tests_executed = (
            int(match.group(1)) if match else 0
        )

        passed = (
            result.get("status")
                == "awaiting_human_review"
            and result.get("tests_passed") is True
            and test_result.get("exit_code") == 0
            and tests_executed == case["test_count"]
            and re.search(
                r"^OK$", output, re.MULTILINE
            ) is not None
        )

        final_status = (
            "awaiting_human_review"
            if passed else "failed"
        )

        latency = round(
            time.perf_counter() - start, 3
        )

        stored_result = {
            "analysis": result.get("analysis"),
            "plan": result.get("plan"),
            "patch": result.get("patch"),
            "modified_files": result.get(
                "modified_files", []
            ),
            "tests_passed": passed,
            "tests_executed": tests_executed,
            "test_result": test_result,
            "review": result.get("review"),
            "patch_error": result.get("patch_error"),
            "worker_pid": os.getpid(),
            "execution_time": latency
        }

        attempts = result.get("attempt", 0)

    except Exception as error:

        error_message = type(error).__name__

        if isinstance(error, genai_errors.APIError):
            code = error.code

            categories = {
                400: "Invalid request",
                401: "Authentication failed",
                403: "Permission denied",
                404: "Model or resource unavailable",
                429: "Rate limit or quota exceeded",
                500: "Internal provider error",
                502: "Bad gateway",
                503: "Service unavailable",
                504: "Gateway timeout"
            }

            category = categories.get(
                code, "Provider request failed"
            )

            error_message = (
                f"Gemini API error {code}: {category}"
            )

        print(
            f"[Worker] Task {task_id} failed: {error_message}",
            flush=True
        )

        transition_task(
            task_id,
            "running",
            "failed",
            message="Worker execution failed",
            error=error_message
        )

        if isinstance(error, genai_errors.APIError):
            raise RuntimeError(error_message) from None

        raise

    updated = transition_task(
        task_id,
        "running",
        final_status,
        message="Repair execution completed",
        result=stored_result,
        attempts=attempts,
        error=None if passed else "Repair unsuccessful"
    )

    if not updated:
        raise RuntimeError(
            "Could not persist final task status"
        )

    print(
        f"[Worker] Finished {task_id}: "
        f"{final_status} in {latency}s",
        flush=True
    )

    return {
        "task_id": task_id,
        "status": final_status
    }
