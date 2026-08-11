"""Bassin repository."""

from __future__ import annotations

from typing import Optional, Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.bassin import Bassin
from app.repositories.base import BaseRepository


class BassinRepository(BaseRepository[Bassin]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Bassin, session)

    async def get(self, id_bassin: int) -> Optional[Bassin]:
        return await self.get_by_id(id_bassin, "id_bassin")

    async def list_by_exploitation(self, id_exploitation: int) -> Sequence[Bassin]:
        result = await self.session.execute(
            select(Bassin)
            .where(Bassin.id_exploitation == id_exploitation)
            .order_by(Bassin.nom)
        )
        return result.scalars().all()

    async def get_by_exploitation_nom(
        self, id_exploitation: int, nom: str
    ) -> Optional[Bassin]:
        result = await self.session.execute(
            select(Bassin).where(
                Bassin.id_exploitation == id_exploitation,
                Bassin.nom == nom,
            )
        )
        return result.scalar_one_or_none()
