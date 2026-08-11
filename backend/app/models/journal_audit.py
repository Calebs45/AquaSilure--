"""ORM model for table journaux_audit (extension v1.1)."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import BigInteger, DateTime, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class JournalAudit(Base):
    """Trace d'audit pour actions sensibles (membres, rôles, sécurité)."""

    __tablename__ = "journaux_audit"

    id_audit: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    id_exploitation: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    id_acteur: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    id_cible: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    action: Mapped[str] = mapped_column(String(80), nullable=False)
    entite: Mapped[str] = mapped_column(String(80), nullable=False)
    ancienne_valeur: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    nouvelle_valeur: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    ip_adresse: Mapped[Optional[str]] = mapped_column(String(45), nullable=True)
    detail: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    date_creation: Mapped[datetime] = mapped_column(
        DateTime(timezone=False),
        nullable=False,
        server_default=func.current_timestamp(3),
    )

    def __repr__(self) -> str:
        return f"<JournalAudit(id={self.id_audit}, action='{self.action}')>"
