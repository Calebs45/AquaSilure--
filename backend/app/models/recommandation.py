"""ORM model for table recommandations."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Optional

from sqlalchemy import BigInteger, DateTime, Enum as SAEnum, ForeignKey, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base
from app.models.enums import (
    CategorieRecommandation,
    PrioriteRecommandation,
    StatutRecommandation,
)

if TYPE_CHECKING:
    from app.models.analyse_bien_etre import AnalyseBienEtre


class Recommandation(Base):
    """Recommandation métier issue d'une analyse de bien-être."""

    __tablename__ = "recommandations"

    id_recommandation: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    id_analyse: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("analyses_bien_etre.id_analyse", ondelete="RESTRICT", onupdate="CASCADE"),
        nullable=False,
        index=True,
    )
    categorie: Mapped[CategorieRecommandation] = mapped_column(
        SAEnum(
            CategorieRecommandation,
            name="categorie_recommandation_enum",
            native_enum=False,
            length=30,
        ),
        nullable=False,
    )
    priorite: Mapped[PrioriteRecommandation] = mapped_column(
        SAEnum(
            PrioriteRecommandation,
            name="priorite_recommandation_enum",
            native_enum=False,
            length=20,
        ),
        nullable=False,
    )
    message: Mapped[str] = mapped_column(Text, nullable=False)
    confiance: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 2), nullable=True)
    benefice_attendu: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    delai_recommande: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    statut: Mapped[StatutRecommandation] = mapped_column(
        SAEnum(
            StatutRecommandation,
            name="statut_recommandation_enum",
            native_enum=False,
            length=20,
        ),
        nullable=False,
        default=StatutRecommandation.NOUVELLE,
        server_default=StatutRecommandation.NOUVELLE.value,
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

    analyse: Mapped["AnalyseBienEtre"] = relationship(
        "AnalyseBienEtre",
        back_populates="recommandations",
    )

    def __repr__(self) -> str:
        return (
            f"<Recommandation(id={self.id_recommandation}, "
            f"priorite={self.priorite})>"
        )
