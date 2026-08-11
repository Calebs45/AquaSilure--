"""ORM model for table notifications (extension v1.1)."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import BigInteger, Boolean, DateTime, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class Notification(Base):
    """Notification in-app destinée à un utilisateur."""

    __tablename__ = "notifications"

    id_notification: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    id_utilisateur: Mapped[int] = mapped_column(BigInteger, nullable=False)
    id_exploitation: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    type_notification: Mapped[str] = mapped_column(String(80), nullable=False)
    titre: Mapped[str] = mapped_column(String(150), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    est_lue: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    date_creation: Mapped[datetime] = mapped_column(
        DateTime(timezone=False),
        nullable=False,
        server_default=func.current_timestamp(3),
    )
    date_lecture: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=False), nullable=True)

    def __repr__(self) -> str:
        return f"<Notification(id={self.id_notification}, type='{self.type_notification}')>"
