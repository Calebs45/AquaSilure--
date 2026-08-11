"""ESP32 / station-facing orchestration service."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy import select

from app.core.exceptions import UnauthorizedError
from app.models.bassin import Bassin
from app.models.enums import NiveauJournal, StatutStation
from app.models.journal_station import JournalStation
from app.models.station import Station
from app.repositories.seuil_repo import SeuilRepository
from app.repositories.station_repo import CapteurRepository, JournalRepository, StationRepository
from app.schemas.iot import LotIngestRequest, LotIngestResponse
from app.schemas.station import StationHeartbeatRequest, StationResponse
from app.schemas.station_iot import (
    StationAuthRequest,
    StationAuthResponse,
    StationConfigCapteur,
    StationConfigResponse,
    StationConfigSeuil,
    StationLogCreate,
    StationLogResponse,
)
from app.security.security import verify_api_key
from app.services.iot_service import IoTService
from app.services.station_service import StationService


class StationIoTService:
    """Facade used by `/api/v1/station/*` routes."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.stations = StationRepository(session)
        self.capteurs = CapteurRepository(session)
        self.journaux = JournalRepository(session)
        self.seuils = SeuilRepository(session)
        self.iot = IoTService(session)
        self.station_svc = StationService(session)

    async def authenticate(self, data: StationAuthRequest) -> StationAuthResponse:
        station = await self.stations.get_by_identifiant(data.identifiant_station)
        if station is None or not verify_api_key(data.api_key, station.cle_api_hash):
            raise UnauthorizedError("Identifiants station invalides")
        if station.statut == StatutStation.DESACTIVEE:
            raise UnauthorizedError("Station désactivée")
        return StationAuthResponse(
            authenticated=True,
            id_station=station.id_station,
            identifiant_station=station.identifiant_station,
            id_bassin=station.id_bassin,
            statut=station.statut.value,
        )

    async def ingest_lot(
        self, station: Station, payload: LotIngestRequest
    ) -> LotIngestResponse:
        return await self.iot.ingest_lot(station, payload)

    async def heartbeat(
        self, station: Station, payload: StationHeartbeatRequest
    ) -> StationResponse:
        updated = await self.station_svc.heartbeat(station, payload)
        return StationResponse.model_validate(updated)

    async def post_log(
        self, station: Station, payload: StationLogCreate
    ) -> StationLogResponse:
        journal = JournalStation(
            id_station=station.id_station,
            niveau=payload.niveau,
            type_evenement=payload.type_evenement[:80],
            message=payload.message,
        )
        journal = await self.journaux.add(journal)
        return StationLogResponse.model_validate(journal)

    async def get_config(self, station: Station) -> StationConfigResponse:
        # Reload with relationships
        result = await self.session.execute(
            select(Station)
            .options(selectinload(Station.capteurs), selectinload(Station.bassin))
            .where(Station.id_station == station.id_station)
        )
        st = result.scalar_one()
        bassin: Bassin = st.bassin
        capteurs = await self.capteurs.list_by_station(st.id_station)
        seuils = await self.seuils.list_by_bassin(st.id_bassin, actifs_only=True)

        return StationConfigResponse(
            id_station=st.id_station,
            identifiant_station=st.identifiant_station,
            nom=st.nom,
            id_bassin=st.id_bassin,
            nom_bassin=bassin.nom if bassin else "",
            version_firmware=st.version_firmware,
            statut=st.statut.value,
            intervalle_mesure_sec=60,
            intervalle_heartbeat_sec=30,
            capteurs=[
                StationConfigCapteur(
                    code_capteur=c.code_capteur,
                    type_capteur=c.type_capteur,
                    unite=c.unite,
                    gpio=c.gpio,
                    statut=c.statut,
                    modele=c.modele,
                )
                for c in capteurs
            ],
            seuils=[
                StationConfigSeuil(
                    type_parametre=s.type_parametre,
                    avertissement_min=s.avertissement_min,
                    avertissement_max=s.avertissement_max,
                    critique_min=s.critique_min,
                    critique_max=s.critique_max,
                    unite=s.unite,
                )
                for s in seuils
            ],
            serveur_time_utc=datetime.now(timezone.utc).replace(tzinfo=None),
        )
