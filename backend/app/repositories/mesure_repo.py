"""Lot acquisition & mesure repositories."""

from __future__ import annotations

from typing import Optional, Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.lot_acquisition import LotAcquisition
from app.models.mesure import Mesure
from app.repositories.base import BaseRepository


class LotRepository(BaseRepository[LotAcquisition]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(LotAcquisition, session)

    async def get(self, id_lot: int) -> Optional[LotAcquisition]:
        result = await self.session.execute(
            select(LotAcquisition)
            .options(selectinload(LotAcquisition.mesures))
            .where(LotAcquisition.id_lot == id_lot)
        )
        return result.scalar_one_or_none()

    async def get_by_identifiant(self, identifiant_lot: str) -> Optional[LotAcquisition]:
        result = await self.session.execute(
            select(LotAcquisition).where(LotAcquisition.identifiant_lot == identifiant_lot)
        )
        return result.scalar_one_or_none()

    async def list_by_station(
        self, id_station: int, offset: int = 0, limit: int = 50
    ) -> Sequence[LotAcquisition]:
        result = await self.session.execute(
            select(LotAcquisition)
            .where(LotAcquisition.id_station == id_station)
            .order_by(LotAcquisition.date_mesure.desc())
            .offset(offset)
            .limit(limit)
        )
        return result.scalars().all()


class MesureRepository(BaseRepository[Mesure]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Mesure, session)

    async def get(self, id_mesure: int) -> Optional[Mesure]:
        return await self.get_by_id(id_mesure, "id_mesure")

    async def list_by_lot(self, id_lot: int) -> Sequence[Mesure]:
        result = await self.session.execute(
            select(Mesure).where(Mesure.id_lot == id_lot)
        )
        return result.scalars().all()

    async def list_by_capteur(
        self, id_capteur: int, offset: int = 0, limit: int = 100
    ) -> Sequence[Mesure]:
        result = await self.session.execute(
            select(Mesure)
            .where(Mesure.id_capteur == id_capteur)
            .order_by(Mesure.date_creation.desc())
            .offset(offset)
            .limit(limit)
        )
        return result.scalars().all()
