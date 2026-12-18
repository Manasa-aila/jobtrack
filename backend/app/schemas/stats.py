from datetime import date

from pydantic import BaseModel

from app.models.application import ApplicationStatus


class StatsSummary(BaseModel):
    total: int
    by_status: dict[ApplicationStatus, int]  # where cards are right now
    applied_count: int  # applications that were ever sent
    responded_count: int  # ...of which reached interview, offer or rejected
    response_rate: float | None  # responded / applied; null until something is applied
    avg_days_per_stage: dict[ApplicationStatus, float | None]  # completed visits only


class FunnelStage(BaseModel):
    stage: ApplicationStatus
    count: int


class WeeklyPoint(BaseModel):
    week_start: date  # Monday (UTC)
    count: int
