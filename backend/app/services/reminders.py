import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.application import Application
from app.models.reminder import Reminder
from app.services.applications import get_owned


class ReminderNotFound(Exception):
    pass


def create_reminder(db: Session, user_id: uuid.UUID, app_id: uuid.UUID, remind_at: datetime) -> Reminder:
    get_owned(db, user_id, app_id)  # raises ApplicationNotFound for someone else's application
    reminder = Reminder(application_id=app_id, remind_at=remind_at)
    db.add(reminder)
    db.commit()
    db.refresh(reminder)
    return reminder


def delete_reminder(db: Session, user_id: uuid.UUID, reminder_id: uuid.UUID) -> None:
    reminder = db.scalar(
        select(Reminder)
        .join(Application, Application.id == Reminder.application_id)
        .where(Reminder.id == reminder_id, Application.user_id == user_id)
    )
    if reminder is None:
        raise ReminderNotFound
    db.delete(reminder)
    db.commit()
