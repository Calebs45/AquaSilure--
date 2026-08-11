"""ORM model for table analyses_bien_etre."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, List

from sqlalchemy import (
    BigInteger,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Numeric,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base
from app.models.enums import EtatBienEtre

if TYPE_CHECKING:
    from app.models.alerte import Alerte
    from app.models.bassin import Bassin
    from app.models.lot_acquisition import LotAcquisition
    from app.models.recommandation import Recommandation


class AnalyseBienEtre(Base):
    """Résultat du moteur de décision (score IBT) pour un lot."""

    __tablename__ = "analyses_bien_etre"

    id_analyse: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    id_bassin: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("bassins.id_bassin", ondelete="RESTRICT", onupdate="CASCADE"),
        nullable=False,
    )
    id_lot: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("lots_acquisition.id_lot", ondelete="RESTRICT", onupdate="CASCADE"),
        nullable=False,
        unique=True,
    )
    score_ibt: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    etat: Mapped[EtatBienEtre] = mapped_column(
        SAEnum(EtatBienEtre, name="etat_bien_etre_enum", native_enum=False, length=20),
        nullable=False,
    )
    version_moteur: Mapped[str] = mapped_column(String(50), nullable=False)
    date_analyse: Mapped[datetime] = mapped_column(
        DateTime(timezone=False),
        nullable=False,
        server_default=func.current_timestamp(3),
    )

    bassin: Mapped["Bassin"] = relationship("Bassin", back_populates="analyses")
    lot: Mapped["LotAcquisition"] = relationship("LotAcquisition", back_populates="analyse")
    recommandations: Mapped[List["Recommandation"]] = relationship(
        "Recommandation",
        back_populates="analyse",
        cascade="save-update, merge",
        passive_deletes=True,
    )
    alertes: Mapped[List["Alerte"]] = relationship(
        "Alerte",
        back_populates="analyse",
        foreign_keys="Alerte.id_analyse",
        cascade="save-update, merge",
        passive_deletes=True,
    )

    def __repr__(self) -> str:
        return f"<AnalyseBienEtre(id={self.id_analyse}, score={self.score_ibt}, etat={self.etat})>"
