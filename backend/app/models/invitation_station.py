"""ORM model for table invitations_station (pairing codes)."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import BigInteger, DateTime, Enum as SAEnum, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base
from app.models.enums import StatutInvitationStation

if TYPE_CHECKING:
    from app.models.bassin import Bassin
    from app.models.station import Station
    from app.models.utilisateur import Utilisateur


class InvitationStation(Base):
    """Code d'activation généré par le propriétaire pour appairer un ESP32."""

    __tablename__ = "invitations_station"

    id_invitation: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    id_bassin: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("bassins.id_bassin", ondelete="CASCADE", onupdate="CASCADE"),
        nullable=False,
    )
    id_utilisateur_createur: Mapped[Optional[int]] = mapped_column(
        BigInteger,
        ForeignKey("utilisateurs.id_utilisateur", ondelete="SET NULL", onupdate="CASCADE"),
        nullable=True,
    )
    code_activation: Mapped[str] = mapped_column(String(32), nullable=False, unique=True)
    statut: Mapped[StatutInvitationStation] = mapped_column(
        SAEnum(
            StatutInvitationStation,
            name="statut_invitation_station_enum",
            native_enum=False,
            length=20,
        ),
        nullable=False,
        default=StatutInvitationStation.EN_ATTENTE,
        server_default=StatutInvitationStation.EN_ATTENTE.value,
    )
    id_station: Mapped[Optional[int]] = mapped_column(
        BigInteger,
        ForeignKey("stations.id_station", ondelete="SET NULL", onupdate="CASCADE"),
        nullable=True,
    )
    date_expiration: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    date_utilisation: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    date_creation: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.current_timestamp(),
    )

    bassin: Mapped["Bassin"] = relationship("Bassin")
    createur: Mapped[Optional["Utilisateur"]] = relationship("Utilisateur")
    station: Mapped[Optional["Station"]] = relationship("Station")

    def __repr__(self) -> str:
        return f"<InvitationStation(code='{self.code_activation}', statut={self.statut})>"
