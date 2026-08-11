"""Seuil repository."""

from __future__ import annotations

from typing import Optional, Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import TypeCapteur
from app.models.seuil import Seuil
from app.repositories.base import BaseRepository


class SeuilRepository(BaseRepository[Seuil]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Seuil, session)

    async def get(self, id_seuil: int) -> Optional[Seuil]:
        return await self.get_by_id(id_seuil, "id_seuil")

    async def list_by_bassin(self, id_bassin: int, actifs_only: bool = False) -> Sequence[Seuil]:
        stmt = select(Seuil).where(Seuil.id_bassin == id_bassin)
        if actifs_only:
            stmt = stmt.where(Seuil.est_actif.is_(True))
        result = await self.session.execute(stmt.order_by(Seuil.type_parametre))
        return result.scalars().all()

    async def get_by_bassin_type(
        self, id_bassin: int, type_parametre: TypeCapteur
    ) -> Optional[Seuil]:
        result = await self.session.execute(
            select(Seuil).where(
                Seuil.id_bassin == id_bassin,
                Seuil.type_parametre == type_parametre,
            )
        )
        return result.scalar_one_or_none()
