from pathlib import Path

from app.services.task_store import (
    create_task,
    transition_task
)


class UnknownRepairCase(ValueError):
    pass


class DispatchUncertain(RuntimeError):

    def __init__(self, task_id):

        self.task_id = task_id

        super().__init__(
            f"Dispatch uncertain for task {task_id}"
        )


def get_case(case_id: str):

    from benchmarks.repair_cases import CASES

    for case in CASES:

        if Path(case["path"]).stem == case_id:
            return case

    raise UnknownRepairCase(
        f"Unknown repair case: {case_id}"
    )


def submit_repair(case_id: str):

    from app.workers.tasks import execute_repair

    case = get_case(case_id)

    task = create_task(
        issue=case["issue"],
        payload={"case_id": case_id}
    )

    task_id = str(task.id)

    queued = transition_task(
        task_id,
        "pending",
        "queued",
        message="Repair prepared for dispatch"
    )

    if not queued:

        raise RuntimeError(
            "Could not queue repair task"
        )

    try:

        execute_repair.apply_async(
            args=[task_id],
            task_id=task_id,
            queue="repairs",
            retry=False
        )

    except Exception as error:

        raise DispatchUncertain(
            task_id
        ) from error

    return task_id
