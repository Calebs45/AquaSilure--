"""User in-app notifications."""

from typing import List

from fastapi import APIRouter, Query

from app.dependencies.deps import CurrentUser, DbSession
from app.schemas.notification import NotificationResponse
from app.services.notification_service import NotificationService

router = APIRouter()


@router.get(
    "",
    response_model=List[NotificationResponse],
    summary="Mes notifications",
)
async def list_notifications(
    user: CurrentUser,
    db: DbSession,
    unread_only: bool = Query(False),
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
) -> List[NotificationResponse]:
    items = await NotificationService(db).list_for_user(
        user, unread_only=unread_only, offset=offset, limit=limit
    )
    return [NotificationResponse.model_validate(n) for n in items]


@router.patch(
    "/{id_notification}/read",
    response_model=NotificationResponse,
    summary="Marquer une notification comme lue",
)
async def mark_notification_read(
    id_notification: int, user: CurrentUser, db: DbSession
) -> NotificationResponse:
    notif = await NotificationService(db).mark_read(user, id_notification)
    return NotificationResponse.model_validate(notif)
