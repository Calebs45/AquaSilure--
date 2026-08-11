"""ORM model for table nourrissages."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Optional

from sqlalchemy import (
    BigInteger,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Numeric,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base
from app.models.enums import ModeNourrissage, StatutNourrissage

if TYPE_CHECKING:
    from app.models.bassin import Bassin
    from app.models.station import Station
    from app.models.utilisateur import Utilisateur


class Nourrissage(Base):
    """Événement de nourrissage (auto, programmé ou manuel)."""

    __tablename__ = "nourrissages"

    id_nourrissage: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    id_bassin: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("bassins.id_bassin", ondelete="RESTRICT", onupdate="CASCADE"),
        nullable=False,
    )
    id_station: Mapped[Optional[int]] = mapped_column(
        BigInteger,
        ForeignKey("stations.id_station", ondelete="SET NULL", onupdate="CASCADE"),
        nullable=True,
    )
    id_utilisateur: Mapped[Optional[int]] = mapped_column(
        BigInteger,
        ForeignKey("utilisateurs.id_utilisateur", ondelete="SET NULL", onupdate="CASCADE"),
        nullable=True,
    )
    quantite_g: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    mode: Mapped[ModeNourrissage] = mapped_column(
        SAEnum(ModeNourrissage, name="mode_nourrissage_enum", native_enum=False, length=20),
        nullable=False,
    )
    date_prevue: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    date_debut: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    date_fin: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    statut: Mapped[StatutNourrissage] = mapped_column(
        SAEnum(StatutNourrissage, name="statut_nourrissage_enum", native_enum=False, length=20),
        nullable=False,
        default=StatutNourrissage.EN_ATTENTE,
        server_default=StatutNourrissage.EN_ATTENTE.value,
    )
    date_creation: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.current_timestamp(),
    )
    date_modification: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp(),
    )

    bassin: Mapped["Bassin"] = relationship("Bassin", back_populates="nourrissages")
    station: Mapped[Optional["Station"]] = relationship(
        "Station",
        back_populates="nourrissages",
        foreign_keys=[id_station],
    )
    utilisateur: Mapped[Optional["Utilisateur"]] = relationship(
        "Utilisateur",
        back_populates="nourrissages",
        foreign_keys=[id_utilisateur],
    )

    def __repr__(self) -> str:
        return f"<Nourrissage(id={self.id_nourrissage}, quantite={self.quantite_g}g)>"
