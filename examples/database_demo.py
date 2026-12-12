from app.services.task_store import (
    create_task,
    get_task,
    transition_task,
    get_task_events
)


def main():

    task = create_task(
        issue="Database lifecycle smoke test",
        payload={
            "case": "shopping_cart",
            "demo": True
        }
    )

    task_id = task.id

    print("Created task:", task_id)
    print("Initial status:", task.status)

    assert transition_task(
        task_id,
        "pending",
        "queued",
        message="Task queued"
    )

    assert transition_task(
        task_id,
        "queued",
        "running",
        message="Worker claimed task"
    )

    duplicate_claim = transition_task(
        task_id,
        "queued",
        "running"
    )

    print(
        "Duplicate claim accepted:",
        duplicate_claim
    )

    assert duplicate_claim is False

    assert transition_task(
        task_id,
        "running",
        "awaiting_human_review",
        message="Simulated repair completed",
        attempts=1,
        result={
            "demo": True,
            "tests_passed": True,
            "tests_executed": 6,
            "patch": "Simulated patch"
        }
    )

    task = get_task(task_id)

    print("\nFINAL TASK")
    print("ID:", task.id)
    print("Status:", task.status)
    print("Attempts:", task.attempts)
    print("Result:", task.result)
    print("Created:", task.created_at)
    print("Started:", task.started_at)
    print("Finished:", task.finished_at)

    print("\nTASK HISTORY")

    events = get_task_events(task_id)

    for event in events:
        print(
            f"{event.from_status} "
            f"-> {event.to_status}"
        )

    assert len(events) == 4

    print("\nDatabase lifecycle test: PASSED")


if __name__ == "__main__":
    main()
