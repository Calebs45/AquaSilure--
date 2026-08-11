"""ORM model for interventions_maintenance."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import BigInteger, DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class InterventionMaintenance(Base):
    __tablename__ = "interventions_maintenance"

    id_intervention: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    id_exploitation: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("exploitations.id_exploitation", ondelete="SET NULL"), nullable=True)
    id_bassin: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("bassins.id_bassin", ondelete="SET NULL"), nullable=True)
    id_station: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("stations.id_station", ondelete="SET NULL"), nullable=True)
    id_capteur: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("capteurs.id_capteur", ondelete="SET NULL"), nullable=True)
    id_utilisateur: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("utilisateurs.id_utilisateur", ondelete="SET NULL"), nullable=True)
    type_intervention: Mapped[str] = mapped_column(String(80), nullable=False)
    titre: Mapped[str] = mapped_column(String(150), nullable=False)
    compte_rendu: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    pieces_remplacees: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    date_intervention: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.current_timestamp()
    )
    date_creation: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.current_timestamp()
    )

    def __repr__(self) -> str:
        return f"<InterventionMaintenance(id={self.id_intervention}, type={self.type_intervention})>"
