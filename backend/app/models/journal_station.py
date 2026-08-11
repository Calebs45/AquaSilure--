"""ORM model for table journaux_station."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, DateTime, Enum as SAEnum, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base
from app.models.enums import NiveauJournal

if TYPE_CHECKING:
    from app.models.station import Station


class JournalStation(Base):
    """Journal technique d'événements d'une station IoT."""

    __tablename__ = "journaux_station"

    id_journal: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    id_station: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("stations.id_station", ondelete="RESTRICT", onupdate="CASCADE"),
        nullable=False,
    )
    niveau: Mapped[NiveauJournal] = mapped_column(
        SAEnum(NiveauJournal, name="niveau_journal_enum", native_enum=False, length=20),
        nullable=False,
    )
    type_evenement: Mapped[str] = mapped_column(String(80), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    date_creation: Mapped[datetime] = mapped_column(
        DateTime(timezone=False),
        nullable=False,
        server_default=func.current_timestamp(3),
    )

    station: Mapped["Station"] = relationship("Station", back_populates="journaux")

    def __repr__(self) -> str:
        return (
            f"<JournalStation(id={self.id_journal}, "
            f"niveau={self.niveau}, type='{self.type_evenement}')>"
        )
