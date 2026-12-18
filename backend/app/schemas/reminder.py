import uuid
from datetime import UTC, datetime

from pydantic import BaseModel, ConfigDict, field_validator


class ReminderCreate(BaseModel):
    remind_at: datetime

    @field_validator("remind_at")
    @classmethod
    def _future_utc(cls, v: datetime) -> datetime:
        if v.tzinfo is None:  # a bare timestamp is taken to be UTC
            v = v.replace(tzinfo=UTC)
        if v <= datetime.now(UTC):
            raise ValueError("remind_at must be in the future")
        return v


class ReminderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    application_id: uuid.UUID
    remind_at: datetime
    sent: bool
