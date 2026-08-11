"""Nourrissage repository."""

from __future__ import annotations

from typing import Optional, Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.nourrissage import Nourrissage
from app.repositories.base import BaseRepository


class NourrissageRepository(BaseRepository[Nourrissage]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Nourrissage, session)

    async def get(self, id_nourrissage: int) -> Optional[Nourrissage]:
        return await self.get_by_id(id_nourrissage, "id_nourrissage")

    async def list_by_bassin(
        self, id_bassin: int, offset: int = 0, limit: int = 50
    ) -> Sequence[Nourrissage]:
        result = await self.session.execute(
            select(Nourrissage)
            .where(Nourrissage.id_bassin == id_bassin)
            .order_by(Nourrissage.date_creation.desc())
            .offset(offset)
            .limit(limit)
        )
        return result.scalars().all()
