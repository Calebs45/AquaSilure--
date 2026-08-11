"""ORM model for table lots_acquisition."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import BigInteger, DateTime, Enum as SAEnum, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base
from app.models.enums import StatutLot

if TYPE_CHECKING:
    from app.models.analyse_bien_etre import AnalyseBienEtre
    from app.models.mesure import Mesure
    from app.models.station import Station


class LotAcquisition(Base):
    """Lot (batch) de mesures reçu d'une station IoT."""

    __tablename__ = "lots_acquisition"

    id_lot: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    id_station: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("stations.id_station", ondelete="RESTRICT", onupdate="CASCADE"),
        nullable=False,
    )
    identifiant_lot: Mapped[str] = mapped_column(String(150), nullable=False, unique=True)
    date_mesure: Mapped[datetime] = mapped_column(DateTime(timezone=False), nullable=False)
    date_reception: Mapped[datetime] = mapped_column(
        DateTime(timezone=False),
        nullable=False,
        server_default=func.current_timestamp(3),
    )
    statut: Mapped[StatutLot] = mapped_column(
        SAEnum(StatutLot, name="statut_lot_enum", native_enum=False, length=20),
        nullable=False,
        default=StatutLot.RECU,
        server_default=StatutLot.RECU.value,
    )

    station: Mapped["Station"] = relationship("Station", back_populates="lots")
    mesures: Mapped[List["Mesure"]] = relationship(
        "Mesure",
        back_populates="lot",
        cascade="save-update, merge",
        passive_deletes=True,
    )
    analyse: Mapped[Optional["AnalyseBienEtre"]] = relationship(
        "AnalyseBienEtre",
        back_populates="lot",
        uselist=False,
        cascade="save-update, merge",
        passive_deletes=True,
    )

    def __repr__(self) -> str:
        return f"<LotAcquisition(id={self.id_lot}, identifiant='{self.identifiant_lot}')>"
