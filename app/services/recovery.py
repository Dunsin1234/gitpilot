from app.services.task_store import (
    get_task,
    transition_task
)


def redispatch_task(task_id):

    from app.workers.tasks import execute_repair

    task = get_task(task_id)

    if task is None:
        raise LookupError("Task not found")

    if task.status != "queued":
        raise ValueError(
            "Only queued tasks can be redispatched"
        )

    execute_repair.apply_async(
        args=[str(task.id)],
        task_id=str(task.id),
        queue="repairs",
        retry=False
    )

    return str(task.id)


def abandon_task(task_id, confirmed=False):

    if not confirmed:
        raise ValueError(
            "Confirm that no worker is executing this task"
        )

    task = get_task(task_id)

    if task is None:
        raise LookupError("Task not found")

    if task.status not in {
        "pending",
        "queued",
        "running"
    }:
        raise ValueError(
            "Task is already in a terminal state"
        )

    return transition_task(
        task_id,
        task.status,
        "failed",
        message="Abandoned task recovered by operator",
        error="Task abandoned after infrastructure failure"
    )
