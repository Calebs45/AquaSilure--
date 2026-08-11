"""Journal technique service (stations + application audit helpers)."""

from __future__ import annotations

from typing import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.dependencies.deps import ensure_exploitation_access
from app.models.enums import NiveauJournal, RoleMembre
from app.models.journal_station import JournalStation
from app.models.utilisateur import Utilisateur
from app.repositories.bassin_repo import BassinRepository
from app.repositories.station_repo import JournalRepository, StationRepository


class JournalService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.journaux = JournalRepository(session)
        self.stations = StationRepository(session)
        self.bassins = BassinRepository(session)

    async def list_by_station(
        self,
        user: Utilisateur,
        id_station: int,
        offset: int = 0,
        limit: int = 50,
    ) -> Sequence[JournalStation]:
        station = await self.stations.get(id_station)
        if station is None:
            raise NotFoundError("Station introuvable")
        bassin = await self.bassins.get(station.id_bassin)
        if bassin is None:
            raise NotFoundError("Bassin introuvable")
        await ensure_exploitation_access(self.session, bassin.id_exploitation, user)
        return await self.journaux.list_by_station(id_station, offset=offset, limit=limit)

    async def create_manual(
        self,
        user: Utilisateur,
        id_station: int,
        niveau: NiveauJournal,
        type_evenement: str,
        message: str,
    ) -> JournalStation:
        station = await self.stations.get(id_station)
        if station is None:
            raise NotFoundError("Station introuvable")
        bassin = await self.bassins.get(station.id_bassin)
        if bassin is None:
            raise NotFoundError("Bassin introuvable")
        await ensure_exploitation_access(
            self.session,
            bassin.id_exploitation,
            user,
            allowed_roles=[
                RoleMembre.PROPRIETAIRE,
                RoleMembre.GESTIONNAIRE,
                RoleMembre.TECHNICIEN,
            ],
        )
        journal = JournalStation(
            id_station=id_station,
            niveau=niveau,
            type_evenement=type_evenement[:80],
            message=message,
        )
        return await self.journaux.add(journal)
