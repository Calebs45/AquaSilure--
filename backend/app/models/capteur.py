"""ORM model for table capteurs."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import (
    BigInteger,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base
from app.models.enums import StatutCapteur, TypeCapteur

if TYPE_CHECKING:
    from app.models.alerte import Alerte
    from app.models.calibration_capteur import CalibrationCapteur
    from app.models.mesure import Mesure
    from app.models.station import Station


class Capteur(Base):
    """Capteur physique rattaché à une station IoT."""

    __tablename__ = "capteurs"
    __table_args__ = (
        UniqueConstraint("id_station", "code_capteur", name="uq_capteurs_station_code"),
    )

    id_capteur: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    id_station: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("stations.id_station", ondelete="RESTRICT", onupdate="CASCADE"),
        nullable=False,
        index=True,
    )
    code_capteur: Mapped[str] = mapped_column(String(50), nullable=False)
    numero_serie: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    type_capteur: Mapped[TypeCapteur] = mapped_column(
        SAEnum(TypeCapteur, name="type_capteur_enum", native_enum=False, length=30),
        nullable=False,
        index=True,
    )
    modele: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    fabricant: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    unite: Mapped[str] = mapped_column(String(20), nullable=False)
    gpio: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    statut: Mapped[StatutCapteur] = mapped_column(
        SAEnum(StatutCapteur, name="statut_capteur_enum", native_enum=False, length=20),
        nullable=False,
        default=StatutCapteur.ACTIF,
        server_default=StatutCapteur.ACTIF.value,
    )
    date_calibrage: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    date_prochaine_calibration: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    id_capteur_remplace: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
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

    station: Mapped["Station"] = relationship("Station", back_populates="capteurs")
    mesures: Mapped[List["Mesure"]] = relationship(
        "Mesure",
        back_populates="capteur",
        cascade="save-update, merge",
        passive_deletes=True,
    )
    alertes: Mapped[List["Alerte"]] = relationship(
        "Alerte",
        back_populates="capteur",
        foreign_keys="Alerte.id_capteur",
        cascade="save-update, merge",
        passive_deletes=True,
    )
    calibrations: Mapped[List["CalibrationCapteur"]] = relationship(
        "CalibrationCapteur",
        back_populates="capteur",
        cascade="save-update, merge",
        passive_deletes=True,
    )

    def __repr__(self) -> str:
        return f"<Capteur(id={self.id_capteur}, code='{self.code_capteur}')>"
