"""Application business logic.

Every function takes `user_id` and filters by it; there is no way to reach a row
without it. A row owned by someone else is indistinguishable from a missing one.
"""

import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.application import Application, ApplicationStatus
from app.models.status_history import StatusHistory
from app.schemas.application import ApplicationCreate, ApplicationMove, ApplicationUpdate

POSITION_STEP = 1024.0
MIN_GAP = 1e-6  # below this, midpoints stop being distinguishable -> renumber the column

SORTS = {
    "position": (Application.status, Application.position, Application.id),
    "created_at": (Application.created_at.asc(), Application.id),
    "-created_at": (Application.created_at.desc(), Application.id),
    "updated_at": (Application.updated_at.asc(), Application.id),
    "-updated_at": (Application.updated_at.desc(), Application.id),
    "company": (func.lower(Application.company).asc(), Application.id),
    "-company": (func.lower(Application.company).desc(), Application.id),
    "follow_up_on": (Application.follow_up_on.asc().nulls_last(), Application.id),
    "-follow_up_on": (Application.follow_up_on.desc().nulls_last(), Application.id),
}


class ApplicationNotFound(Exception):
    pass


def _escape_like(s: str) -> str:
    return s.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def list_applications(
    db: Session,
    user_id: uuid.UUID,
    *,
    status: ApplicationStatus | None,
    q: str | None,
    sort: str,
    page: int,
    size: int,
) -> tuple[list[Application], int]:
    stmt = select(Application).where(Application.user_id == user_id)
    if status is not None:
        stmt = stmt.where(Application.status == status)
    if q:
        pattern = f"%{_escape_like(q.strip())}%"
        stmt = stmt.where(
            or_(
                Application.company.ilike(pattern, escape="\\"),
                Application.role.ilike(pattern, escape="\\"),
            )
        )
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(stmt.order_by(*SORTS[sort]).offset((page - 1) * size).limit(size)).all()
    return list(rows), total


def get_owned(db: Session, user_id: uuid.UUID, app_id: uuid.UUID) -> Application:
    app = db.scalar(select(Application).where(Application.id == app_id, Application.user_id == user_id))
    if app is None:
        raise ApplicationNotFound
    return app


def create_application(db: Session, user_id: uuid.UUID, data: ApplicationCreate) -> Application:
    last = db.scalar(
        select(func.max(Application.position)).where(
            Application.user_id == user_id, Application.status == data.status
        )
    )
    app = Application(
        user_id=user_id,
        **data.model_dump(),
        position=(last or 0.0) + POSITION_STEP,
    )
    app.history.append(StatusHistory(from_status=None, to_status=data.status))
    db.add(app)
    db.commit()
    db.refresh(app)
    return app


def update_application(
    db: Session, user_id: uuid.UUID, app_id: uuid.UUID, data: ApplicationUpdate
) -> Application:
    app = get_owned(db, user_id, app_id)
    changes = data.model_dump(exclude_unset=True)
    # The schema only checks salary when both are sent; re-check against stored values.
    lo = changes.get("salary_min", app.salary_min)
    hi = changes.get("salary_max", app.salary_max)
    if lo is not None and hi is not None and lo > hi:
        raise ValueError("salary_min must be <= salary_max")
    for field, value in changes.items():
        if value is None and field in ("company", "role"):
            continue  # non-nullable columns
        setattr(app, field, value)
    db.commit()
    db.refresh(app)
    return app


def _renumber_if_crowded(db: Session, user_id: uuid.UUID, status: ApplicationStatus) -> None:
    """If two neighbours in a column are (almost) equal, respace the whole column."""
    column = db.scalars(
        select(Application)
        .where(Application.user_id == user_id, Application.status == status)
        .order_by(Application.position, Application.id)
    ).all()
    gaps = (b.position - a.position for a, b in zip(column, column[1:], strict=False))
    if any(g < MIN_GAP for g in gaps):
        for i, card in enumerate(column, start=1):
            card.position = i * POSITION_STEP


def move_application(
    db: Session, user_id: uuid.UUID, app_id: uuid.UUID, data: ApplicationMove
) -> Application:
    app = get_owned(db, user_id, app_id)
    if data.status != app.status:
        app.history.append(StatusHistory(from_status=app.status, to_status=data.status))
        app.status = data.status
    app.position = data.position  # normally the only row touched
    db.flush()
    _renumber_if_crowded(db, user_id, app.status)
    db.commit()
    db.refresh(app)
    return app


def delete_application(db: Session, user_id: uuid.UUID, app_id: uuid.UUID) -> None:
    app = get_owned(db, user_id, app_id)
    db.delete(app)
    db.commit()
