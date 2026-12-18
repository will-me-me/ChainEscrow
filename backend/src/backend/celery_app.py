from celery import Celery
from celery.schedules import crontab

from backend.core.config import settings

celery = Celery(
    "chainescrow",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=["backend.tasks.indexer"]

)
celery.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    beat_schedule={
        "sync-escrow-events": {
            "task": "backend.tasks.indexer.sync_events",
            "schedule": 15.0,  # every 15 seconds
        },
    },
)