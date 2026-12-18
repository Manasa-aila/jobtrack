from celery import Celery

from app.core.config import settings

celery_app = Celery("jobtrack", broker=settings.redis_url, include=["app.worker.tasks"])
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_acks_late=True,  # a worker crash mid-task redelivers it instead of losing it
    task_reject_on_worker_lost=True,
    beat_schedule={
        "send-due-reminders": {
            "task": "app.worker.tasks.send_due_reminders",
            "schedule": 15 * 60,  # every 15 minutes
        },
    },
)
