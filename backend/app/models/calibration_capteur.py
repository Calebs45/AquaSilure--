"""ORM model for calibrations_capteur."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import BigInteger, DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base

if TYPE_CHECKING:
    from app.models.capteur import Capteur
    from app.models.utilisateur import Utilisateur


class CalibrationCapteur(Base):
    __tablename__ = "calibrations_capteur"

    id_calibration: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    id_capteur: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("capteurs.id_capteur", ondelete="CASCADE", onupdate="CASCADE"),
        nullable=False,
    )
    id_utilisateur: Mapped[Optional[int]] = mapped_column(
        BigInteger,
        ForeignKey("utilisateurs.id_utilisateur", ondelete="SET NULL", onupdate="CASCADE"),
        nullable=True,
    )
    methode: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    resultat: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    date_calibration: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.current_timestamp()
    )
    date_prochaine: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    capteur: Mapped["Capteur"] = relationship("Capteur", back_populates="calibrations")
    utilisateur: Mapped[Optional["Utilisateur"]] = relationship("Utilisateur")

    def __repr__(self) -> str:
        return f"<CalibrationCapteur(id={self.id_calibration}, capteur={self.id_capteur})>"
