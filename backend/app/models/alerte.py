"""ORM model for table alertes."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import (
    BigInteger,
    DateTime,
    Enum as SAEnum,
    Float,
    ForeignKey,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base
from app.models.enums import GraviteAlerte, StatutAlerte

if TYPE_CHECKING:
    from app.models.analyse_bien_etre import AnalyseBienEtre
    from app.models.bassin import Bassin
    from app.models.capteur import Capteur
    from app.models.mesure import Mesure
    from app.models.utilisateur import Utilisateur


class Alerte(Base):
    """Alerte opérationnelle liée à un bassin (mesure / analyse / capteur)."""

    __tablename__ = "alertes"

    id_alerte: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    id_bassin: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("bassins.id_bassin", ondelete="RESTRICT", onupdate="CASCADE"),
        nullable=False,
    )
    id_capteur: Mapped[Optional[int]] = mapped_column(
        BigInteger,
        ForeignKey("capteurs.id_capteur", ondelete="SET NULL", onupdate="CASCADE"),
        nullable=True,
    )
    id_mesure: Mapped[Optional[int]] = mapped_column(
        BigInteger,
        ForeignKey("mesures.id_mesure", ondelete="SET NULL", onupdate="CASCADE"),
        nullable=True,
    )
    id_analyse: Mapped[Optional[int]] = mapped_column(
        BigInteger,
        ForeignKey("analyses_bien_etre.id_analyse", ondelete="SET NULL", onupdate="CASCADE"),
        nullable=True,
    )
    id_utilisateur_prise_en_compte: Mapped[Optional[int]] = mapped_column(
        BigInteger,
        ForeignKey("utilisateurs.id_utilisateur", ondelete="SET NULL", onupdate="CASCADE"),
        nullable=True,
    )
    id_utilisateur_resolution: Mapped[Optional[int]] = mapped_column(
        BigInteger,
        ForeignKey("utilisateurs.id_utilisateur", ondelete="SET NULL", onupdate="CASCADE"),
        nullable=True,
    )
    type_alerte: Mapped[str] = mapped_column(String(80), nullable=False)
    gravite: Mapped[GraviteAlerte] = mapped_column(
        SAEnum(GraviteAlerte, name="gravite_alerte_enum", native_enum=False, length=20),
        nullable=False,
    )
    titre: Mapped[str] = mapped_column(String(150), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    valeur_detectee: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    statut: Mapped[StatutAlerte] = mapped_column(
        SAEnum(StatutAlerte, name="statut_alerte_enum", native_enum=False, length=20),
        nullable=False,
        default=StatutAlerte.OUVERTE,
        server_default=StatutAlerte.OUVERTE.value,
    )
    date_creation: Mapped[datetime] = mapped_column(
        DateTime(timezone=False),
        nullable=False,
        server_default=func.current_timestamp(3),
    )
    date_prise_en_compte: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=False),
        nullable=True,
    )
    date_resolution: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=False),
        nullable=True,
    )

    bassin: Mapped["Bassin"] = relationship("Bassin", back_populates="alertes")
    capteur: Mapped[Optional["Capteur"]] = relationship(
        "Capteur",
        back_populates="alertes",
        foreign_keys=[id_capteur],
    )
    mesure: Mapped[Optional["Mesure"]] = relationship(
        "Mesure",
        back_populates="alertes",
        foreign_keys=[id_mesure],
    )
    analyse: Mapped[Optional["AnalyseBienEtre"]] = relationship(
        "AnalyseBienEtre",
        back_populates="alertes",
        foreign_keys=[id_analyse],
    )
    utilisateur_prise_en_compte: Mapped[Optional["Utilisateur"]] = relationship(
        "Utilisateur",
        back_populates="alertes_prises_en_compte",
        foreign_keys=[id_utilisateur_prise_en_compte],
    )
    utilisateur_resolution: Mapped[Optional["Utilisateur"]] = relationship(
        "Utilisateur",
        back_populates="alertes_resolues",
        foreign_keys=[id_utilisateur_resolution],
    )

    def __repr__(self) -> str:
        return f"<Alerte(id={self.id_alerte}, gravite={self.gravite}, statut={self.statut})>"
