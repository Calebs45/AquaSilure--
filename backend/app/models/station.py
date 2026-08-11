"""ORM model for table stations."""

from __future__ import annotations

from datetime import date, datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import (
    BigInteger,
    Date,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Integer,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base
from app.models.enums import StatutStation

if TYPE_CHECKING:
    from app.models.bassin import Bassin
    from app.models.capteur import Capteur
    from app.models.journal_station import JournalStation
    from app.models.lot_acquisition import LotAcquisition
    from app.models.nourrissage import Nourrissage


class Station(Base):
    """Station IoT / ESP32 installée sur un bassin."""

    __tablename__ = "stations"

    id_station: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    id_bassin: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("bassins.id_bassin", ondelete="RESTRICT", onupdate="CASCADE"),
        nullable=False,
        index=True,
    )
    identifiant_station: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    numero_serie: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, unique=True)
    adresse_mac: Mapped[Optional[str]] = mapped_column(String(30), nullable=True, unique=True)
    nom: Mapped[str] = mapped_column(String(120), nullable=False)
    cle_api_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    version_firmware: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    statut: Mapped[StatutStation] = mapped_column(
        SAEnum(StatutStation, name="statut_station_enum", native_enum=False, length=20),
        nullable=False,
        default=StatutStation.HORS_LIGNE,
        server_default=StatutStation.HORS_LIGNE.value,
        index=True,
    )
    derniere_activite: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=False), nullable=True)
    rssi_wifi: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    batterie_pct: Mapped[Optional[float]] = mapped_column(nullable=True)
    tension_v: Mapped[Optional[float]] = mapped_column(nullable=True)
    uptime_secondes: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    ssid: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    ip_locale: Mapped[Optional[str]] = mapped_column(String(45), nullable=True)
    nb_redemarrages: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    configuration_version_appliquee: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    derniere_sync_configuration: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    temperature_esp_c: Mapped[Optional[float]] = mapped_column(nullable=True)
    date_derniere_maintenance: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    date_installation: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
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

    bassin: Mapped["Bassin"] = relationship("Bassin", back_populates="stations")
    capteurs: Mapped[List["Capteur"]] = relationship(
        "Capteur",
        back_populates="station",
        cascade="save-update, merge",
        passive_deletes=True,
    )
    lots: Mapped[List["LotAcquisition"]] = relationship(
        "LotAcquisition",
        back_populates="station",
        cascade="save-update, merge",
        passive_deletes=True,
    )
    journaux: Mapped[List["JournalStation"]] = relationship(
        "JournalStation",
        back_populates="station",
        cascade="save-update, merge",
        passive_deletes=True,
    )
    nourrissages: Mapped[List["Nourrissage"]] = relationship(
        "Nourrissage",
        back_populates="station",
        foreign_keys="Nourrissage.id_station",
        cascade="save-update, merge",
        passive_deletes=True,
    )

    def __repr__(self) -> str:
        return (
            f"<Station(id={self.id_station}, "
            f"identifiant='{self.identifiant_station}')>"
        )
