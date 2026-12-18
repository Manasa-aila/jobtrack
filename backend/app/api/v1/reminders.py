import uuid

from fastapi import APIRouter, HTTPException, Response, status

from app.core.deps import CurrentUser, DbSession
from app.models.reminder import Reminder
from app.schemas.reminder import ReminderCreate, ReminderOut
from app.services import applications as app_svc
from app.services import reminders as svc

router = APIRouter(tags=["reminders"])


@router.post(
    "/applications/{app_id}/reminders", response_model=ReminderOut, status_code=status.HTTP_201_CREATED
)
def create_reminder(app_id: uuid.UUID, body: ReminderCreate, db: DbSession, user: CurrentUser) -> Reminder:
    try:
        return svc.create_reminder(db, user.id, app_id, body.remind_at)
    except app_svc.ApplicationNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Application not found") from None


@router.delete("/reminders/{reminder_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_reminder(reminder_id: uuid.UUID, db: DbSession, user: CurrentUser) -> Response:
    try:
        svc.delete_reminder(db, user.id, reminder_id)
    except svc.ReminderNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Reminder not found") from None
    return Response(status_code=status.HTTP_204_NO_CONTENT)
