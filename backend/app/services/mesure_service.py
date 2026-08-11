"""Mesure & lot read service for the dashboard / API."""

from __future__ import annotations

from typing import Optional, Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.dependencies.deps import ensure_exploitation_access
from app.models.lot_acquisition import LotAcquisition
from app.models.mesure import Mesure
from app.models.utilisateur import Utilisateur
from app.repositories.bassin_repo import BassinRepository
from app.repositories.mesure_repo import LotRepository, MesureRepository
from app.repositories.station_repo import StationRepository


class MesureService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.lots = LotRepository(session)
        self.mesures = MesureRepository(session)
        self.stations = StationRepository(session)
        self.bassins = BassinRepository(session)

    async def get_lot(self, user: Utilisateur, id_lot: int) -> LotAcquisition:
        lot = await self.lots.get(id_lot)
        if lot is None:
            raise NotFoundError("Lot introuvable")
        station = await self.stations.get(lot.id_station)
        if station is None:
            raise NotFoundError("Station du lot introuvable")
        bassin = await self.bassins.get(station.id_bassin)
        if bassin is None:
            raise NotFoundError("Bassin introuvable")
        await ensure_exploitation_access(self.session, bassin.id_exploitation, user)
        return lot

    async def list_lots_by_station(
        self,
        user: Utilisateur,
        id_station: int,
        offset: int = 0,
        limit: int = 50,
    ) -> Sequence[LotAcquisition]:
        station = await self.stations.get(id_station)
        if station is None:
            raise NotFoundError("Station introuvable")
        bassin = await self.bassins.get(station.id_bassin)
        if bassin is None:
            raise NotFoundError("Bassin introuvable")
        await ensure_exploitation_access(self.session, bassin.id_exploitation, user)
        return await self.lots.list_by_station(id_station, offset=offset, limit=limit)

    async def list_mesures_by_capteur(
        self,
        user: Utilisateur,
        id_capteur: int,
        offset: int = 0,
        limit: int = 100,
    ) -> Sequence[Mesure]:
        from app.repositories.station_repo import CapteurRepository

        cap = await CapteurRepository(self.session).get(id_capteur)
        if cap is None:
            raise NotFoundError("Capteur introuvable")
        station = await self.stations.get(cap.id_station)
        if station is None:
            raise NotFoundError("Station introuvable")
        bassin = await self.bassins.get(station.id_bassin)
        if bassin is None:
            raise NotFoundError("Bassin introuvable")
        await ensure_exploitation_access(self.session, bassin.id_exploitation, user)
        return await self.mesures.list_by_capteur(id_capteur, offset=offset, limit=limit)

    async def get_mesure(self, user: Utilisateur, id_mesure: int) -> Mesure:
        mesure = await self.mesures.get(id_mesure)
        if mesure is None:
            raise NotFoundError("Mesure introuvable")
        # Access check via lot → station → bassin
        lot = await self.lots.get(mesure.id_lot)
        if lot is None:
            raise NotFoundError("Lot introuvable")
        await self.get_lot(user, lot.id_lot)
        return mesure
