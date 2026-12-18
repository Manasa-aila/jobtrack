import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query, Response, status

from app.core.deps import CurrentUser, DbSession
from app.models.application import Application, ApplicationStatus
from app.schemas.application import (
    ApplicationCreate,
    ApplicationDetail,
    ApplicationMove,
    ApplicationOut,
    ApplicationPage,
    ApplicationUpdate,
)
from app.services import applications as svc

router = APIRouter(prefix="/applications", tags=["applications"])

NOT_FOUND = HTTPException(status.HTTP_404_NOT_FOUND, "Application not found")

SortKey = Literal[
    "position",
    "created_at",
    "-created_at",
    "updated_at",
    "-updated_at",
    "company",
    "-company",
    "follow_up_on",
    "-follow_up_on",
]


@router.get("", response_model=ApplicationPage)
def list_applications(
    db: DbSession,
    user: CurrentUser,
    status_filter: Annotated[ApplicationStatus | None, Query(alias="status")] = None,
    q: Annotated[str | None, Query(max_length=200)] = None,
    sort: SortKey = "position",
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> ApplicationPage:
    items, total = svc.list_applications(
        db, user.id, status=status_filter, q=q, sort=sort, page=page, size=size
    )
    return ApplicationPage(items=items, total=total, page=page, size=size)


@router.post("", response_model=ApplicationOut, status_code=status.HTTP_201_CREATED)
def create_application(body: ApplicationCreate, db: DbSession, user: CurrentUser) -> Application:
    return svc.create_application(db, user.id, body)


@router.get("/{app_id}", response_model=ApplicationDetail)
def get_application(app_id: uuid.UUID, db: DbSession, user: CurrentUser) -> Application:
    try:
        return svc.get_owned(db, user.id, app_id)
    except svc.ApplicationNotFound:
        raise NOT_FOUND from None


@router.patch("/{app_id}", response_model=ApplicationOut)
def update_application(
    app_id: uuid.UUID, body: ApplicationUpdate, db: DbSession, user: CurrentUser
) -> Application:
    try:
        return svc.update_application(db, user.id, app_id, body)
    except svc.ApplicationNotFound:
        raise NOT_FOUND from None
    except ValueError as e:
        raise HTTPException(422, str(e)) from None


@router.patch("/{app_id}/move", response_model=ApplicationOut)
def move_application(
    app_id: uuid.UUID, body: ApplicationMove, db: DbSession, user: CurrentUser
) -> Application:
    try:
        return svc.move_application(db, user.id, app_id, body)
    except svc.ApplicationNotFound:
        raise NOT_FOUND from None


@router.delete("/{app_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_application(app_id: uuid.UUID, db: DbSession, user: CurrentUser) -> Response:
    try:
        svc.delete_application(db, user.id, app_id)
    except svc.ApplicationNotFound:
        raise NOT_FOUND from None
    return Response(status_code=status.HTTP_204_NO_CONTENT)
