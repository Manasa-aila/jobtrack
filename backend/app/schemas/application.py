import uuid
from datetime import date, datetime
from typing import Self
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.application import ApplicationStatus
from app.schemas.reminder import ReminderOut


class _SalaryCheck(BaseModel):
    @field_validator("job_url", check_fields=False)
    @classmethod
    def _check_url(cls, v: str | None) -> str | None:
        if v is None or not v.strip():
            return None
        v = v.strip()
        parsed = urlparse(v)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise ValueError("job_url must be a valid http(s) URL")
        return v

    @model_validator(mode="after")
    def _check_salary(self) -> Self:
        lo, hi = getattr(self, "salary_min", None), getattr(self, "salary_max", None)
        if lo is not None and hi is not None and lo > hi:
            raise ValueError("salary_min must be <= salary_max")
        return self


class ApplicationCreate(_SalaryCheck):
    company: str = Field(min_length=1, max_length=200)
    role: str = Field(min_length=1, max_length=200)
    job_url: str | None = Field(default=None, max_length=1000)
    location: str | None = Field(default=None, max_length=200)
    salary_min: int | None = Field(default=None, ge=0)
    salary_max: int | None = Field(default=None, ge=0)
    status: ApplicationStatus = ApplicationStatus.wishlist
    applied_on: date | None = None
    follow_up_on: date | None = None
    notes: str | None = None


class ApplicationUpdate(_SalaryCheck):
    """PATCH body. Status/position are changed only via /move so history stays accurate."""

    model_config = ConfigDict(extra="forbid")

    company: str | None = Field(default=None, min_length=1, max_length=200)
    role: str | None = Field(default=None, min_length=1, max_length=200)
    job_url: str | None = Field(default=None, max_length=1000)
    location: str | None = Field(default=None, max_length=200)
    salary_min: int | None = Field(default=None, ge=0)
    salary_max: int | None = Field(default=None, ge=0)
    applied_on: date | None = None
    follow_up_on: date | None = None
    notes: str | None = None


class ApplicationMove(BaseModel):
    status: ApplicationStatus
    # The client computes this (e.g. midpoint of the neighbouring cards), so one row changes.
    position: float


class ApplicationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company: str
    role: str
    job_url: str | None
    location: str | None
    salary_min: int | None
    salary_max: int | None
    status: ApplicationStatus
    position: float
    applied_on: date | None
    follow_up_on: date | None
    notes: str | None
    created_at: datetime
    updated_at: datetime


class ApplicationPage(BaseModel):
    items: list[ApplicationOut]
    total: int
    page: int
    size: int


class StatusHistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    from_status: ApplicationStatus | None
    to_status: ApplicationStatus
    changed_at: datetime


class ApplicationDetail(ApplicationOut):
    history: list[StatusHistoryOut]
    reminders: list[ReminderOut]
