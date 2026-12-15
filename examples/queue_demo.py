import time
import argparse

from app.services.repair_jobs import submit_repair

from app.services.task_store import (
    get_task,
    get_task_events
)


TERMINAL_STATES = {
    "awaiting_human_review",
    "failed"
}


def display_task(task_id):

    task = get_task(task_id)

    if task is None:
        raise SystemExit("Task not found")

    print("\n" + "=" * 60)
    print("DEVPILOT TASK")
    print("=" * 60)

    print("ID:", task.id)
    print("Issue:", task.issue)
    print("Status:", task.status)
    print("Attempts:", task.attempts)
    print("Created:", task.created_at)
    print("Started:", task.started_at)
    print("Finished:", task.finished_at)

    if task.result:

        result = task.result

        print(
            "Worker PID:",
            result.get("worker_pid")
        )

        print(
            "Tests passed:",
            result.get("tests_passed")
        )

        print(
            "Tests executed:",
            result.get("tests_executed")
        )

        print(
            "Execution time:",
            result.get("execution_time")
        )

        print("\nPROPOSED PATCH")
        print(result.get("patch"))

        print("\nCODE REVIEW")
        print(result.get("review"))

    if task.error:
        print("\nError:", task.error)

    print("\nTASK HISTORY")

    for event in get_task_events(task_id):

        print(
            f"{event.created_at} | "
            f"{event.from_status} -> "
            f"{event.to_status}"
        )


def wait_for_task(task_id, timeout=180):

    deadline = time.monotonic() + timeout
    previous = None

    while time.monotonic() < deadline:

        task = get_task(task_id)

        if task is None:
            raise SystemExit("Task not found")

        if task.status != previous:

            print(
                "Current status:", task.status,
                flush=True
            )

            previous = task.status

        if task.status in TERMINAL_STATES:

            display_task(task_id)
            return

        time.sleep(1)

    print(
        "Monitoring timed out. "
        "The task may still be running."
    )


def main():

    parser = argparse.ArgumentParser()

    commands = parser.add_subparsers(
        dest="command",
        required=True
    )

    submit = commands.add_parser("submit")
    submit.add_argument("case_id")

    status = commands.add_parser("status")
    status.add_argument("task_id")

    wait = commands.add_parser("wait")
    wait.add_argument("task_id")

    args = parser.parse_args()

    if args.command == "submit":

        print(submit_repair(args.case_id))

    elif args.command == "status":

        display_task(args.task_id)

    elif args.command == "wait":

        wait_for_task(args.task_id)


if __name__ == "__main__":
    main()
