"""Vue métier des stations / capteurs (frontend client — sans GPIO/clés)."""

from __future__ import annotations

from typing import List, Optional, Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import NotFoundError
from app.models.capteur import Capteur
from app.models.enums import StatutStation
from app.models.lot_acquisition import LotAcquisition
from app.models.mesure import Mesure
from app.models.station import Station
from app.models.utilisateur import Utilisateur
from app.repositories.bassin_repo import BassinRepository
from app.repositories.station_repo import StationRepository
from app.schemas.metier import (
    CapteurMetierResponse,
    StationMetierResponse,
    StationMetierUpdate,
)
from app.services.authorization_service import AuthorizationService
from app.utils.codes import libelle_capteur


class MetierStationService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.authz = AuthorizationService(session)
        self.stations = StationRepository(session)
        self.bassins = BassinRepository(session)

    async def _access_station(self, user: Utilisateur, id_station: int) -> Station:
        station = await self.stations.get(id_station)
        if station is None:
            raise NotFoundError("Station introuvable")
        bassin = await self.bassins.get(station.id_bassin)
        if bassin is None:
            raise NotFoundError("Bassin introuvable")
        await self.authz.can_read(user, bassin.id_exploitation)
        return station

    async def list_by_bassin(
        self, user: Utilisateur, id_bassin: int
    ) -> List[StationMetierResponse]:
        bassin = await self.bassins.get(id_bassin)
        if bassin is None:
            raise NotFoundError("Bassin introuvable")
        await self.authz.can_read(user, bassin.id_exploitation)
        rows = await self.stations.list_by_bassin(id_bassin)
        out: List[StationMetierResponse] = []
        for s in rows:
            out.append(await self._to_metier(s))
        return out

    async def get(self, user: Utilisateur, id_station: int) -> StationMetierResponse:
        station = await self._access_station(user, id_station)
        # reload with capteurs
        result = await self.session.execute(
            select(Station)
            .options(selectinload(Station.capteurs))
            .where(Station.id_station == id_station)
        )
        station = result.scalar_one()
        return await self._to_metier(station)

    async def rename(
        self, user: Utilisateur, id_station: int, data: StationMetierUpdate
    ) -> StationMetierResponse:
        station = await self._access_station(user, id_station)
        bassin = await self.bassins.get(station.id_bassin)
        assert bassin is not None
        await self.authz.can_manage_bassin(user, bassin.id_exploitation)
        if data.nom is not None:
            station.nom = data.nom.strip()
        await self.session.flush()
        await self.session.refresh(station)
        return await self._to_metier(station)

    async def _to_metier(self, station: Station) -> StationMetierResponse:
        capteurs = list(getattr(station, "capteurs", None) or [])
        if not capteurs:
            result = await self.session.execute(
                select(Capteur).where(Capteur.id_station == station.id_station)
            )
            capteurs = list(result.scalars().all())

        cap_dtos: List[CapteurMetierResponse] = []
        for c in capteurs:
            last_val, last_date = await self._last_mesure(c.id_capteur)
            cap_dtos.append(
                CapteurMetierResponse(
                    id_capteur=c.id_capteur,
                    type_capteur=c.type_capteur,
                    libelle=libelle_capteur(c.type_capteur.value),
                    unite=c.unite,
                    statut=c.statut.value if hasattr(c.statut, "value") else str(c.statut),
                    derniere_valeur=last_val,
                    date_derniere_mesure=last_date,
                )
            )

        return StationMetierResponse(
            id_station=station.id_station,
            nom=station.nom,
            id_bassin=station.id_bassin,
            statut=station.statut,
            en_ligne=station.statut == StatutStation.EN_LIGNE,
            derniere_communication=station.derniere_activite,
            version_firmware=station.version_firmware,
            capteurs=cap_dtos,
        )

    async def _last_mesure(
        self, id_capteur: int
    ) -> tuple[Optional[float], Optional[object]]:
        stmt = (
            select(Mesure.valeur, LotAcquisition.date_mesure)
            .join(LotAcquisition, LotAcquisition.id_lot == Mesure.id_lot)
            .where(Mesure.id_capteur == id_capteur)
            .order_by(LotAcquisition.date_mesure.desc())
            .limit(1)
        )
        result = await self.session.execute(stmt)
        row = result.first()
        if row is None:
            return None, None
        return float(row[0]), row[1]
