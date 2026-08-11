"""ORM model for table bassins."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import (
    BigInteger,
    Date,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base
from app.models.enums import StatutBassin

if TYPE_CHECKING:
    from app.models.alerte import Alerte
    from app.models.analyse_bien_etre import AnalyseBienEtre
    from app.models.exploitation import Exploitation
    from app.models.nourrissage import Nourrissage
    from app.models.referentiel import Espece
    from app.models.seuil import Seuil
    from app.models.site import Site
    from app.models.station import Station


class Bassin(Base):
    """Bassin d'élevage rattaché à une exploitation (et optionnellement un site)."""

    __tablename__ = "bassins"
    __table_args__ = (
        UniqueConstraint("id_exploitation", "nom", name="uq_bassins_exploitation_nom"),
    )

    id_bassin: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    id_exploitation: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("exploitations.id_exploitation", ondelete="RESTRICT", onupdate="CASCADE"),
        nullable=False,
        index=True,
    )
    id_site: Mapped[Optional[int]] = mapped_column(
        BigInteger,
        ForeignKey("sites.id_site", ondelete="SET NULL", onupdate="CASCADE"),
        nullable=True,
        index=True,
    )
    # v1.4: nullable during migration; existing free-text `espece` remains compatible.
    id_espece: Mapped[Optional[int]] = mapped_column(
        BigInteger,
        ForeignKey("especes.id_espece", ondelete="SET NULL", onupdate="CASCADE"),
        nullable=True,
        index=True,
    )
    nom: Mapped[str] = mapped_column(String(120), nullable=False)
    code_bassin: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    type_bassin: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    espece: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
        default="Clarias gariepinus",
        server_default="Clarias gariepinus",
    )
    volume_m3: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    profondeur_m: Mapped[Optional[Decimal]] = mapped_column(Numeric(6, 2), nullable=True)
    profondeur_max_m: Mapped[Optional[Decimal]] = mapped_column(Numeric(6, 2), nullable=True)
    superficie_m2: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    capacite_poissons: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    nombre_poissons: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    date_mise_en_service: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    statut: Mapped[StatutBassin] = mapped_column(
        SAEnum(StatutBassin, name="statut_bassin_enum", native_enum=False, length=20),
        nullable=False,
        default=StatutBassin.ACTIF,
        server_default=StatutBassin.ACTIF.value,
    )
    # Lifecycle separate from production status: a basin can be active administratively
    # while still waiting for biological configuration or technical installation.
    statut_operationnel: Mapped[str] = mapped_column(
        String(40),
        nullable=False,
        default="CONFIGURATION_REQUIRED",
        server_default="CONFIGURATION_REQUIRED",
        index=True,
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

    exploitation: Mapped["Exploitation"] = relationship("Exploitation", back_populates="bassins")
    site: Mapped[Optional["Site"]] = relationship("Site", back_populates="bassins")
    espece_reference: Mapped[Optional["Espece"]] = relationship("Espece", foreign_keys=[id_espece])
    stations: Mapped[List["Station"]] = relationship(
        "Station",
        back_populates="bassin",
        cascade="save-update, merge",
        passive_deletes=True,
    )
    seuils: Mapped[List["Seuil"]] = relationship(
        "Seuil",
        back_populates="bassin",
        cascade="save-update, merge",
        passive_deletes=True,
    )
    analyses: Mapped[List["AnalyseBienEtre"]] = relationship(
        "AnalyseBienEtre",
        back_populates="bassin",
        cascade="save-update, merge",
        passive_deletes=True,
    )
    alertes: Mapped[List["Alerte"]] = relationship(
        "Alerte",
        back_populates="bassin",
        cascade="save-update, merge",
        passive_deletes=True,
    )
    nourrissages: Mapped[List["Nourrissage"]] = relationship(
        "Nourrissage",
        back_populates="bassin",
        cascade="save-update, merge",
        passive_deletes=True,
    )

    def __repr__(self) -> str:
        return f"<Bassin(id={self.id_bassin}, nom='{self.nom}')>"
