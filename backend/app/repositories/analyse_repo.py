"""Analyse, recommandation, alerte repositories."""

from __future__ import annotations

from typing import Optional, Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.alerte import Alerte
from app.models.analyse_bien_etre import AnalyseBienEtre
from app.models.enums import StatutAlerte
from app.models.recommandation import Recommandation
from app.repositories.base import BaseRepository


class AnalyseRepository(BaseRepository[AnalyseBienEtre]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(AnalyseBienEtre, session)

    async def get(self, id_analyse: int) -> Optional[AnalyseBienEtre]:
        result = await self.session.execute(
            select(AnalyseBienEtre)
            .options(selectinload(AnalyseBienEtre.recommandations))
            .where(AnalyseBienEtre.id_analyse == id_analyse)
        )
        return result.scalar_one_or_none()

    async def list_by_bassin(
        self, id_bassin: int, offset: int = 0, limit: int = 50
    ) -> Sequence[AnalyseBienEtre]:
        result = await self.session.execute(
            select(AnalyseBienEtre)
            .options(selectinload(AnalyseBienEtre.recommandations))
            .where(AnalyseBienEtre.id_bassin == id_bassin)
            .order_by(AnalyseBienEtre.date_analyse.desc())
            .offset(offset)
            .limit(limit)
        )
        return result.scalars().all()


class RecommandationRepository(BaseRepository[Recommandation]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Recommandation, session)

    async def get(self, id_recommandation: int) -> Optional[Recommandation]:
        return await self.get_by_id(id_recommandation, "id_recommandation")


class AlerteRepository(BaseRepository[Alerte]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Alerte, session)

    async def get(self, id_alerte: int) -> Optional[Alerte]:
        return await self.get_by_id(id_alerte, "id_alerte")

    async def list_by_bassin(
        self,
        id_bassin: int,
        statut: Optional[StatutAlerte] = None,
        offset: int = 0,
        limit: int = 50,
    ) -> Sequence[Alerte]:
        stmt = select(Alerte).where(Alerte.id_bassin == id_bassin)
        if statut is not None:
            stmt = stmt.where(Alerte.statut == statut)
        result = await self.session.execute(
            stmt.order_by(Alerte.date_creation.desc()).offset(offset).limit(limit)
        )
        return result.scalars().all()

    async def list_actives(
        self, id_bassin: Optional[int] = None, offset: int = 0, limit: int = 50
    ) -> Sequence[Alerte]:
        stmt = select(Alerte).where(
            Alerte.statut.in_([StatutAlerte.OUVERTE, StatutAlerte.PRISE_EN_COMPTE])
        )
        if id_bassin is not None:
            stmt = stmt.where(Alerte.id_bassin == id_bassin)
        result = await self.session.execute(
            stmt.order_by(Alerte.date_creation.desc()).offset(offset).limit(limit)
        )
        return result.scalars().all()
