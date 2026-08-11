"""ORM model for table sites."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, Numeric, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base

if TYPE_CHECKING:
    from app.models.bassin import Bassin
    from app.models.exploitation import Exploitation


class Site(Base):
    """Site physique rattaché à une exploitation (contient des bassins)."""

    __tablename__ = "sites"
    __table_args__ = (
        UniqueConstraint("id_exploitation", "nom", name="uq_sites_exploitation_nom"),
    )

    id_site: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    id_exploitation: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("exploitations.id_exploitation", ondelete="RESTRICT", onupdate="CASCADE"),
        nullable=False,
        index=True,
    )
    nom: Mapped[str] = mapped_column(String(150), nullable=False)
    code_site: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    localisation: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    latitude: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 7), nullable=True)
    longitude: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 7), nullable=True)
    est_actif: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="1")
    date_creation: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.current_timestamp()
    )
    date_modification: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp(),
    )

    exploitation: Mapped["Exploitation"] = relationship("Exploitation", back_populates="sites")
    bassins: Mapped[List["Bassin"]] = relationship(
        "Bassin",
        back_populates="site",
        cascade="save-update, merge",
        passive_deletes=True,
    )

    def __repr__(self) -> str:
        return f"<Site(id={self.id_site}, nom='{self.nom}')>"
