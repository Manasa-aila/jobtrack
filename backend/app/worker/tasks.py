"""Background jobs.

Reliability rules:
* A reminder is marked `sent` only AFTER the email call succeeds, so a failure leaves it
  due and it is picked up again (at-least-once; the row lock below makes a duplicate
  send unlikely rather than impossible).
* Each task opens its own DB session.
* `send_reminder_email` is idempotent: an already-sent reminder is a no-op.
* Retries use exponential backoff, up to 3 times; the final failure is logged with the
  reminder id.
"""

import logging
import uuid
from datetime import UTC, datetime

from celery import Task
from sqlalchemy import select

from app.core.config import settings
from app.db import session as db_session
from app.models.application import Application
from app.models.reminder import Reminder
from app.models.user import User
from app.worker import mailer
from app.worker.celery_app import celery_app

logger = logging.getLogger(__name__)


def render_reminder_email(app: Application) -> tuple[str, str]:
    subject = f"Follow up: {app.role} at {app.company}"
    lines = [f"Time to follow up on your application for {app.role} at {app.company}.", ""]
    lines.append(f"Status: {app.status.value}")
    if app.job_url:
        lines.append(f"Posting: {app.job_url}")
    if app.notes:
        lines += ["", "Your notes:", app.notes]
    lines += ["", f"Open your board: {settings.frontend_url}/board"]
    return subject, "\n".join(lines)


class _ReminderTask(Task):
    def on_failure(self, exc, task_id, args, kwargs, einfo):  # after the last retry
        logger.error("Reminder %s could not be sent after retries: %r", args[0] if args else "?", exc)


@celery_app.task(name="app.worker.tasks.send_due_reminders")
def send_due_reminders() -> int:
    """Beat entry point: find unsent reminders that are due and queue one email task each."""
    now = datetime.now(UTC)
    with db_session.SessionLocal() as db:
        due = db.scalars(select(Reminder.id).where(Reminder.sent.is_(False), Reminder.remind_at <= now)).all()
    for reminder_id in due:
        send_reminder_email.delay(str(reminder_id))
    return len(due)


@celery_app.task(
    name="app.worker.tasks.send_reminder_email",
    base=_ReminderTask,
    autoretry_for=(Exception,),
    retry_backoff=True,  # 1s, 2s, 4s ...
    retry_backoff_max=600,
    retry_jitter=True,
    max_retries=3,
)
def send_reminder_email(reminder_id: str) -> bool:
    """Email one reminder. Returns True if an email was sent."""
    with db_session.SessionLocal() as db:
        # Lock the row so two workers handling the same reminder can't both send it.
        reminder = db.scalar(
            select(Reminder).where(Reminder.id == uuid.UUID(reminder_id)).with_for_update(skip_locked=True)
        )
        if reminder is None or reminder.sent:
            return False
        app = db.get(Application, reminder.application_id)
        user = db.get(User, app.user_id)
        subject, body = render_reminder_email(app)
        mailer.send_email(user.email, subject, body)  # raises -> retry, `sent` stays False
        reminder.sent = True
        db.commit()
        return True
