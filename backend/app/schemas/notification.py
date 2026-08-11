"""Notification schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from app.schemas.common import ORMModel


class NotificationResponse(ORMModel):
    id_notification: int
    id_utilisateur: int
    id_exploitation: Optional[int] = None
    type_notification: str
    titre: str
    message: str
    est_lue: bool
    date_creation: datetime
    date_lecture: Optional[datetime] = None
