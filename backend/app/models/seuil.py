"""ORM model for table seuils."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Enum as SAEnum,
    Float,
    ForeignKey,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base
from app.models.enums import TypeCapteur

if TYPE_CHECKING:
    from app.models.bassin import Bassin


class Seuil(Base):
    """Seuils d'avertissement / critiques par bassin et type de paramètre."""

    __tablename__ = "seuils"
    __table_args__ = (
        UniqueConstraint("id_bassin", "type_parametre", name="uq_seuils_bassin_parametre"),
    )

    id_seuil: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    id_bassin: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("bassins.id_bassin", ondelete="RESTRICT", onupdate="CASCADE"),
        nullable=False,
    )
    type_parametre: Mapped[TypeCapteur] = mapped_column(
        SAEnum(TypeCapteur, name="type_parametre_seuil_enum", native_enum=False, length=30),
        nullable=False,
    )
    avertissement_min: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    avertissement_max: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    critique_min: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    critique_max: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    unite: Mapped[str] = mapped_column(String(20), nullable=False)
    est_actif: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="1")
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

    bassin: Mapped["Bassin"] = relationship("Bassin", back_populates="seuils")

    def __repr__(self) -> str:
        return f"<Seuil(id={self.id_seuil}, type={self.type_parametre})>"
