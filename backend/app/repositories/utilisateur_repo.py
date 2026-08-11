"""Utilisateur repository."""

from __future__ import annotations

from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.utilisateur import Utilisateur
from app.repositories.base import BaseRepository


class UtilisateurRepository(BaseRepository[Utilisateur]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Utilisateur, session)

    async def get(self, id_utilisateur: int) -> Optional[Utilisateur]:
        return await self.get_by_id(id_utilisateur, "id_utilisateur")

    async def get_by_email(self, email: str) -> Optional[Utilisateur]:
        result = await self.session.execute(
            select(Utilisateur).where(Utilisateur.email == email.lower().strip())
        )
        return result.scalar_one_or_none()
