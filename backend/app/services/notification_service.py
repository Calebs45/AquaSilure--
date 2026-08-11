"""In-app notification service (email hook can be added later)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional, Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.models.notification import Notification
from app.models.utilisateur import Utilisateur
from app.utils.logging import get_logger

logger = get_logger("notifications")


class NotificationService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def notify(
        self,
        *,
        id_utilisateur: int,
        type_notification: str,
        titre: str,
        message: str,
        id_exploitation: Optional[int] = None,
    ) -> Notification:
        notif = Notification(
            id_utilisateur=id_utilisateur,
            id_exploitation=id_exploitation,
            type_notification=type_notification[:80],
            titre=titre[:150],
            message=message,
        )
        self.session.add(notif)
        await self.session.flush()
        await self.session.refresh(notif)
        logger.info(
            "notification user=%s type=%s exp=%s",
            id_utilisateur,
            type_notification,
            id_exploitation,
        )
        return notif

    async def list_for_user(
        self,
        user: Utilisateur,
        *,
        unread_only: bool = False,
        offset: int = 0,
        limit: int = 50,
    ) -> Sequence[Notification]:
        stmt = select(Notification).where(
            Notification.id_utilisateur == user.id_utilisateur
        )
        if unread_only:
            stmt = stmt.where(Notification.est_lue.is_(False))
        result = await self.session.execute(
            stmt.order_by(Notification.date_creation.desc()).offset(offset).limit(limit)
        )
        return result.scalars().all()

    async def mark_read(self, user: Utilisateur, id_notification: int) -> Notification:
        result = await self.session.execute(
            select(Notification).where(
                Notification.id_notification == id_notification,
                Notification.id_utilisateur == user.id_utilisateur,
            )
        )
        notif = result.scalar_one_or_none()
        if notif is None:
            raise NotFoundError("Notification introuvable")
        notif.est_lue = True
        notif.date_lecture = datetime.now(timezone.utc).replace(tzinfo=None)
        await self.session.flush()
        await self.session.refresh(notif)
        return notif
