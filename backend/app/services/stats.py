"""Dashboard statistics, all scoped to one user.

The aggregation functions are pure (plain lists in, numbers out) so they can be unit
tested without a database; the thin `load_*` helpers do the user-scoped queries.
A job seeker has tens to low hundreds of applications, so computing in Python from
`status_history` is simpler than SQL window functions and works on any database.
"""

import uuid
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.application import Application, ApplicationStatus
from app.models.status_history import StatusHistory

S = ApplicationStatus
# Pipeline order. "rejected" is a terminal side-branch, not a rung of the ladder.
LADDER = [S.wishlist, S.applied, S.interview, S.offer]
RANK = {s: i for i, s in enumerate(LADDER)}
RESPONDED = {S.interview, S.offer, S.rejected}


@dataclass(frozen=True)
class Transition:
    application_id: uuid.UUID
    to_status: ApplicationStatus
    changed_at: datetime


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)  # SQLite returns naive


# ---------- pure aggregation ----------


def by_application(transitions: list[Transition]) -> dict[uuid.UUID, list[Transition]]:
    grouped: dict[uuid.UUID, list[Transition]] = defaultdict(list)
    for t in sorted(transitions, key=lambda t: _aware(t.changed_at)):
        grouped[t.application_id].append(t)
    return grouped


def funnel(transitions: list[Transition]) -> list[tuple[ApplicationStatus, int]]:
    """How many applications ever reached each stage.

    Ladder stages count an application if it got *at least* that far, so skipping a
    column (wishlist -> offer) still counts as having applied; the funnel never grows
    toward the narrow end. Rejected is the number of applications ever rejected.
    """
    reached = {s: 0 for s in S}
    for steps in by_application(transitions).values():
        best = max((RANK[t.to_status] for t in steps if t.to_status in RANK), default=-1)
        for stage in LADDER:
            if RANK[stage] <= best:
                reached[stage] += 1
        if any(t.to_status == S.rejected for t in steps):
            reached[S.rejected] += 1
    return [(s, reached[s]) for s in S]


def response_rate(transitions: list[Transition]) -> tuple[int, int, float | None]:
    """(applied, responded, rate). Cards that never left the wishlist don't count."""
    applied = responded = 0
    for steps in by_application(transitions).values():
        stages = {t.to_status for t in steps}
        if stages - {S.wishlist}:
            applied += 1
        if stages & RESPONDED:
            responded += 1
    return applied, responded, (responded / applied if applied else None)


def avg_days_per_stage(transitions: list[Transition]) -> dict[ApplicationStatus, float | None]:
    """Mean days spent in each stage, over visits that have ended (the card moved on)."""
    spent: dict[ApplicationStatus, list[float]] = {s: [] for s in S}
    for steps in by_application(transitions).values():
        for cur, nxt in zip(steps, steps[1:], strict=False):
            days = (_aware(nxt.changed_at) - _aware(cur.changed_at)).total_seconds() / 86400
            spent[cur.to_status].append(days)
    return {s: (round(sum(v) / len(v), 2) if v else None) for s, v in spent.items()}


def week_start(d: date) -> date:
    return d - timedelta(days=d.weekday())


def weekly_counts(created: list[datetime], weeks: int, today: date) -> list[tuple[date, int]]:
    """Applications created per week for the last `weeks` weeks, zero-filled, oldest first."""
    first = week_start(today) - timedelta(weeks=weeks - 1)
    counts = {first + timedelta(weeks=i): 0 for i in range(weeks)}
    for dt in created:
        wk = week_start(_aware(dt).date())
        if wk in counts:
            counts[wk] += 1
    return sorted(counts.items())


# ---------- user-scoped loading ----------


def load_transitions(db: Session, user_id: uuid.UUID) -> list[Transition]:
    rows = db.execute(
        select(StatusHistory.application_id, StatusHistory.to_status, StatusHistory.changed_at)
        .join(Application, Application.id == StatusHistory.application_id)
        .where(Application.user_id == user_id)
    ).all()
    return [Transition(*r) for r in rows]


def status_counts(db: Session, user_id: uuid.UUID) -> dict[ApplicationStatus, int]:
    rows = db.execute(
        select(Application.status, func.count())
        .where(Application.user_id == user_id)
        .group_by(Application.status)
    ).all()
    counts = {s: 0 for s in S}
    counts.update({status: n for status, n in rows})
    return counts


def created_dates(db: Session, user_id: uuid.UUID) -> list[datetime]:
    return list(db.scalars(select(Application.created_at).where(Application.user_id == user_id)))
