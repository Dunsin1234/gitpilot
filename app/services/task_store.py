import uuid
import os

from datetime import datetime, timezone

from sqlalchemy import select, func, text
from sqlalchemy.exc import SQLAlchemyError

from app.db.models import RepairTask, TaskEvent
from app.db.session import SessionLocal


ALLOWED_TRANSITIONS = {
    "pending": {"queued", "failed"},
    "queued": {"running", "failed"},
    "running": {
        "awaiting_human_review",
        "failed"
    },
    "awaiting_human_review": set(),
    "failed": set()
}



OUTSTANDING_STATUSES = (
    "pending",
    "queued",
    "running"
)

QUEUE_LOCK_ID = 84721903


class QueueCapacityExceeded(RuntimeError):
    pass


class QueueAdmissionUnavailable(RuntimeError):
    pass


def enforce_queue_capacity(db):

    try:
        limit = int(
            os.getenv("GITPILOT_QUEUE_CAPACITY", "10")
        )

        if limit <= 0:
            raise ValueError

    except ValueError:
        raise QueueAdmissionUnavailable(
            "Invalid queue capacity configuration"
        ) from None

    try:
        db.execute(text(
            "SET TRANSACTION ISOLATION LEVEL READ COMMITTED"
        ))

        db.execute(text(
            "SET LOCAL lock_timeout = '5s'"
        ))

        db.execute(
            text("SELECT pg_advisory_xact_lock(:key)"),
            {"key": QUEUE_LOCK_ID}
        )

        outstanding = db.scalar(
            select(func.count())
            .select_from(RepairTask)
            .where(
                RepairTask.status.in_(
                    OUTSTANDING_STATUSES
                )
            )
        )

    except SQLAlchemyError:
        raise QueueAdmissionUnavailable(
            "Queue admission service unavailable"
        ) from None

    if outstanding >= limit:
        raise QueueCapacityExceeded(
            "Repair queue is at capacity"
        )


def create_task(issue: str, payload: dict):

    with SessionLocal() as db:

        with db.begin():

            enforce_queue_capacity(db)

            task = RepairTask(
                issue=issue,
                payload=payload,
                status="pending"
            )

            db.add(task)
            db.flush()

            db.add(
                TaskEvent(
                    task_id=task.id,
                    from_status=None,
                    to_status="pending",
                    message="Task created"
                )
            )

        return task


def get_task(task_id: str | uuid.UUID):

    with SessionLocal() as db:

        return db.get(
            RepairTask,
            uuid.UUID(str(task_id))
        )


def list_tasks(limit: int = 20):

    limit = max(1, min(limit, 100))

    with SessionLocal() as db:

        statement = (
            select(RepairTask)
            .order_by(RepairTask.created_at.desc())
            .limit(limit)
        )

        return list(
            db.scalars(statement).all()
        )


def transition_task(
    task_id: str | uuid.UUID,
    expected_status: str,
    new_status: str,
    message: str | None = None,
    result: dict | None = None,
    error: str | None = None,
    attempts: int | None = None
):

    if new_status not in ALLOWED_TRANSITIONS.get(
        expected_status, set()
    ):
        raise ValueError(
            f"Invalid transition: "
            f"{expected_status} -> {new_status}"
        )

    with SessionLocal() as db:

        with db.begin():

            statement = (
                select(RepairTask)
                .where(
                    RepairTask.id
                    == uuid.UUID(str(task_id))
                )
                .with_for_update()
            )

            task = db.scalar(statement)

            if task is None:
                raise LookupError("Task not found")

            if task.status != expected_status:
                return False

            task.status = new_status

            now = datetime.now(timezone.utc)

            if new_status == "running":
                task.started_at = now

            if new_status in {
                "awaiting_human_review",
                "failed"
            }:
                task.finished_at = now

            if result is not None:
                task.result = result

            if error is not None:
                task.error = error

            if attempts is not None:
                task.attempts = attempts

            db.add(
                TaskEvent(
                    task_id=task.id,
                    from_status=expected_status,
                    to_status=new_status,
                    message=message
                )
            )

        return True


def get_task_events(task_id: str | uuid.UUID):

    with SessionLocal() as db:

        statement = (
            select(TaskEvent)
            .where(
                TaskEvent.task_id
                == uuid.UUID(str(task_id))
            )
            .order_by(TaskEvent.created_at.asc())
        )

        return list(
            db.scalars(statement).all()
        )
