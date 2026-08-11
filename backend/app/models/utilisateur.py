"""ORM model for table utilisateurs."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import BigInteger, Boolean, DateTime, Enum as SAEnum, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base
from app.models.enums import RolePlateforme

if TYPE_CHECKING:
    from app.models.alerte import Alerte
    from app.models.membre_exploitation import MembreExploitation
    from app.models.nourrissage import Nourrissage


class Utilisateur(Base):
    """Utilisateur de la plateforme Aquasilure."""

    __tablename__ = "utilisateurs"

    id_utilisateur: Mapped[int] = mapped_column(
        BigInteger().with_variant(BigInteger(), "mysql"),
        primary_key=True,
        autoincrement=True,
    )
    prenom: Mapped[str] = mapped_column(String(80), nullable=False)
    nom: Mapped[str] = mapped_column(String(80), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    mot_de_passe_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    est_actif: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    role_plateforme: Mapped[RolePlateforme] = mapped_column(
        SAEnum(RolePlateforme, name="role_plateforme_enum", native_enum=False, length=30),
        nullable=False,
        default=RolePlateforme.CLIENT,
        server_default=RolePlateforme.CLIENT.value,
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

    @property
    def is_technicien_plateforme(self) -> bool:
        return self.role_plateforme == RolePlateforme.TECHNICIEN_AQUASILURE

    # Relations
    memberships: Mapped[List["MembreExploitation"]] = relationship(
        "MembreExploitation",
        back_populates="utilisateur",
        cascade="save-update, merge",
        passive_deletes=True,
    )
    nourrissages: Mapped[List["Nourrissage"]] = relationship(
        "Nourrissage",
        back_populates="utilisateur",
        foreign_keys="Nourrissage.id_utilisateur",
        cascade="save-update, merge",
        passive_deletes=True,
    )
    alertes_prises_en_compte: Mapped[List["Alerte"]] = relationship(
        "Alerte",
        back_populates="utilisateur_prise_en_compte",
        foreign_keys="Alerte.id_utilisateur_prise_en_compte",
        cascade="save-update, merge",
        passive_deletes=True,
    )
    alertes_resolues: Mapped[List["Alerte"]] = relationship(
        "Alerte",
        back_populates="utilisateur_resolution",
        foreign_keys="Alerte.id_utilisateur_resolution",
        cascade="save-update, merge",
        passive_deletes=True,
    )

    def __repr__(self) -> str:
        return f"<Utilisateur(id={self.id_utilisateur}, email='{self.email}')>"
