import os

from celery import Celery


celery_app = Celery(
    "devpilot",
    broker=os.getenv(
        "CELERY_BROKER_URL",
        "redis://127.0.0.1:6380/0"
    ),
    include=["app.workers.tasks"]
)


celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],

    task_default_queue="repairs",
    task_ignore_result=True,

    worker_concurrency=2,
    worker_prefetch_multiplier=1,

    task_acks_late=False,
    task_publish_retry=False,

    broker_connection_retry_on_startup=True,
    broker_connection_timeout=5,

    broker_transport_options={
        "socket_connect_timeout": 5,
        "socket_timeout": 5
    },

    timezone="UTC",
    enable_utc=True
)
