"""ORM model for evenements (unified timeline)."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import BigInteger, DateTime, Enum as SAEnum, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base
from app.models.enums import NiveauJournal


class Evenement(Base):
    __tablename__ = "evenements"

    id_evenement: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    id_exploitation: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    id_site: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    id_bassin: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    id_station: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    id_capteur: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    type_evenement: Mapped[str] = mapped_column(String(80), nullable=False)
    niveau: Mapped[NiveauJournal] = mapped_column(
        SAEnum(NiveauJournal, name="niveau_evenement_enum", native_enum=False, length=20),
        nullable=False,
        default=NiveauJournal.INFO,
        server_default=NiveauJournal.INFO.value,
    )
    titre: Mapped[str] = mapped_column(String(150), nullable=False)
    message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    payload_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    date_evenement: Mapped[datetime] = mapped_column(
        DateTime(timezone=False),
        nullable=False,
        server_default=func.current_timestamp(3),
    )

    def __repr__(self) -> str:
        return f"<Evenement(id={self.id_evenement}, type={self.type_evenement})>"
