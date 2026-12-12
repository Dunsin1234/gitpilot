import os

from datetime import datetime, timezone, timedelta

from redis import Redis
from sqlalchemy import select, func, text

from app.db.models import RepairTask
from app.db.session import SessionLocal, get_engine


def check_dependencies():

    services = {}

    try:
        with get_engine().connect() as conn:
            conn.execute(text("SELECT 1"))

        services["postgres"] = "healthy"

    except Exception:
        services["postgres"] = "unavailable"

    redis_client = None

    try:
        redis_client = Redis.from_url(
            os.getenv(
                "CELERY_BROKER_URL",
                "redis://127.0.0.1:6380/0"
            ),
            socket_connect_timeout=2,
            socket_timeout=2
        )

        services["redis"] = (
            "healthy" if redis_client.ping()
            else "unavailable"
        )

    except Exception:
        services["redis"] = "unavailable"

    finally:
        if redis_client is not None:
            redis_client.close()

    healthy = all(
        value == "healthy"
        for value in services.values()
    )

    return {
        "status": "ready" if healthy else "degraded",
        "services": services
    }


def get_system_metrics():

    with SessionLocal() as db:

        rows = db.execute(
            select(
                RepairTask.status,
                func.count(RepairTask.id)
            ).group_by(RepairTask.status)
        ).all()

        counts = {
            "pending": 0,
            "queued": 0,
            "running": 0,
            "awaiting_human_review": 0,
            "failed": 0
        }

        counts.update(dict(rows))

        total = sum(counts.values())

        successful = counts["awaiting_human_review"]
        failed = counts["failed"]

        completed = successful + failed

        success_rate = (
            successful / completed * 100
            if completed else None
        )

        return {
            "total_tasks": total,
            "completed_tasks": completed,
            "successful_tasks": successful,
            "failed_tasks": failed,
            "active_tasks": (
                counts["queued"] + counts["running"]
            ),
            "success_rate": (
                round(success_rate, 2)
                if success_rate is not None
                else None
            ),
            "status_counts": counts
        }


def find_stalled_tasks(minutes=5):

    cutoff = (
        datetime.now(timezone.utc)
        - timedelta(minutes=minutes)
    )

    with SessionLocal() as db:

        statement = (
            select(RepairTask)
            .where(
                RepairTask.status.in_(
                    ["pending", "queued", "running"]
                ),
                RepairTask.updated_at < cutoff
            )
            .order_by(RepairTask.updated_at.asc())
        )

        tasks = db.scalars(statement).all()

        return [
            {
                "task_id": str(task.id),
                "status": task.status,
                "updated_at": task.updated_at.isoformat(),
                "issue": task.issue
            }
            for task in tasks
        ]
