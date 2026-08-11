"""Station, capteur, journal repositories."""

from __future__ import annotations

from typing import Optional, Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.capteur import Capteur
from app.models.journal_station import JournalStation
from app.models.station import Station
from app.repositories.base import BaseRepository


class StationRepository(BaseRepository[Station]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Station, session)

    async def get(self, id_station: int) -> Optional[Station]:
        result = await self.session.execute(
            select(Station)
            .options(selectinload(Station.capteurs))
            .where(Station.id_station == id_station)
        )
        return result.scalar_one_or_none()

    async def get_by_identifiant(self, identifiant: str) -> Optional[Station]:
        result = await self.session.execute(
            select(Station)
            .options(selectinload(Station.capteurs), selectinload(Station.bassin))
            .where(Station.identifiant_station == identifiant)
        )
        return result.scalar_one_or_none()

    async def list_by_bassin(self, id_bassin: int) -> Sequence[Station]:
        result = await self.session.execute(
            select(Station)
            .where(Station.id_bassin == id_bassin)
            .order_by(Station.nom)
        )
        return result.scalars().all()


class CapteurRepository(BaseRepository[Capteur]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Capteur, session)

    async def get(self, id_capteur: int) -> Optional[Capteur]:
        return await self.get_by_id(id_capteur, "id_capteur")

    async def list_by_station(self, id_station: int) -> Sequence[Capteur]:
        result = await self.session.execute(
            select(Capteur)
            .where(Capteur.id_station == id_station)
            .order_by(Capteur.code_capteur)
        )
        return result.scalars().all()

    async def get_by_station_code(
        self, id_station: int, code_capteur: str
    ) -> Optional[Capteur]:
        result = await self.session.execute(
            select(Capteur).where(
                Capteur.id_station == id_station,
                Capteur.code_capteur == code_capteur,
            )
        )
        return result.scalar_one_or_none()


class JournalRepository(BaseRepository[JournalStation]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(JournalStation, session)

    async def list_by_station(
        self, id_station: int, offset: int = 0, limit: int = 50
    ) -> Sequence[JournalStation]:
        result = await self.session.execute(
            select(JournalStation)
            .where(JournalStation.id_station == id_station)
            .order_by(JournalStation.date_creation.desc())
            .offset(offset)
            .limit(limit)
        )
        return result.scalars().all()
