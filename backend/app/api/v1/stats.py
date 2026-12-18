from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Query

from app.core.deps import CurrentUser, DbSession
from app.schemas.stats import FunnelStage, StatsSummary, WeeklyPoint
from app.services import stats as svc

router = APIRouter(prefix="/stats", tags=["stats"])


@router.get("/summary", response_model=StatsSummary)
def summary(db: DbSession, user: CurrentUser) -> StatsSummary:
    transitions = svc.load_transitions(db, user.id)
    by_status = svc.status_counts(db, user.id)
    applied, responded, rate = svc.response_rate(transitions)
    return StatsSummary(
        total=sum(by_status.values()),
        by_status=by_status,
        applied_count=applied,
        responded_count=responded,
        response_rate=rate,
        avg_days_per_stage=svc.avg_days_per_stage(transitions),
    )


@router.get("/funnel", response_model=list[FunnelStage])
def funnel(db: DbSession, user: CurrentUser) -> list[FunnelStage]:
    return [FunnelStage(stage=s, count=n) for s, n in svc.funnel(svc.load_transitions(db, user.id))]


@router.get("/weekly", response_model=list[WeeklyPoint])
def weekly(
    db: DbSession,
    user: CurrentUser,
    weeks: Annotated[int, Query(ge=1, le=52)] = 12,
) -> list[WeeklyPoint]:
    today = datetime.now(UTC).date()
    points = svc.weekly_counts(svc.created_dates(db, user.id), weeks, today)
    return [WeeklyPoint(week_start=w, count=n) for w, n in points]
