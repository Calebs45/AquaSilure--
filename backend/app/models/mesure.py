"""ORM model for table mesures."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, List

from sqlalchemy import (
    BigInteger,
    DateTime,
    Enum as SAEnum,
    Float,
    ForeignKey,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base
from app.models.enums import QualiteMesure

if TYPE_CHECKING:
    from app.models.alerte import Alerte
    from app.models.capteur import Capteur
    from app.models.lot_acquisition import LotAcquisition


class Mesure(Base):
    """Mesure individuelle d'un capteur dans un lot d'acquisition."""

    __tablename__ = "mesures"
    __table_args__ = (
        UniqueConstraint("id_lot", "id_capteur", name="uq_mesures_lot_capteur"),
    )

    id_mesure: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    id_lot: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("lots_acquisition.id_lot", ondelete="RESTRICT", onupdate="CASCADE"),
        nullable=False,
    )
    id_capteur: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("capteurs.id_capteur", ondelete="RESTRICT", onupdate="CASCADE"),
        nullable=False,
    )
    valeur: Mapped[float] = mapped_column(Float, nullable=False)
    qualite: Mapped[QualiteMesure] = mapped_column(
        SAEnum(QualiteMesure, name="qualite_mesure_enum", native_enum=False, length=20),
        nullable=False,
        default=QualiteMesure.VALIDE,
        server_default=QualiteMesure.VALIDE.value,
        index=True,
    )
    date_creation: Mapped[datetime] = mapped_column(
        DateTime(timezone=False),
        nullable=False,
        server_default=func.current_timestamp(3),
    )

    lot: Mapped["LotAcquisition"] = relationship("LotAcquisition", back_populates="mesures")
    capteur: Mapped["Capteur"] = relationship("Capteur", back_populates="mesures")
    alertes: Mapped[List["Alerte"]] = relationship(
        "Alerte",
        back_populates="mesure",
        foreign_keys="Alerte.id_mesure",
        cascade="save-update, merge",
        passive_deletes=True,
    )

    def __repr__(self) -> str:
        return f"<Mesure(id={self.id_mesure}, valeur={self.valeur})>"
