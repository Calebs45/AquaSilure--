"""Surface IoT ESP32 : mesures, heartbeat, discovery, config, events."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError
from app.models.capteur import Capteur
from app.models.enums import NiveauJournal, StatutCapteur, StatutStation
from app.models.journal_station import JournalStation
from app.models.installation_iot import ConfigurationDeployment, HeartbeatStation, StationConfiguration
from app.models.referentiel import ConfigurationBassin
from app.models.station import Station
from app.repositories.seuil_repo import SeuilRepository
from app.repositories.station_repo import CapteurRepository, JournalRepository
from app.schemas.iot import LotIngestRequest, LotIngestResponse, MesureIngestItem
from app.schemas.iot_device import (
    CapteurDiscoveryRequest,
    CapteurDiscoveryResponse,
    EventIoTRequest,
    HeartbeatIoTRequest,
    MesuresIoTRequest,
    StationConfigIoTResponse,
)
from app.schemas.station import StationResponse
from app.services.iot_service import IoTService
from app.services.pairing_service import PairingService
from app.utils.codes import generate_capteur_code


class IoTDeviceService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.iot = IoTService(session)
        self.capteurs = CapteurRepository(session)
        self.seuils = SeuilRepository(session)
        self.journaux = JournalRepository(session)
        self.pairing = PairingService(session)

    async def post_mesures(
        self, station: Station, payload: MesuresIoTRequest
    ) -> LotIngestResponse:
        """Map type_capteur ou code_capteur → codes station, puis pipeline IBT."""
        caps = await self.capteurs.list_by_station(station.id_station)
        by_code: Dict[str, Capteur] = {c.code_capteur: c for c in caps}
        by_type: Dict[str, List[Capteur]] = {}
        for c in caps:
            by_type.setdefault(c.type_capteur.value, []).append(c)

        items: List[MesureIngestItem] = []
        for m in payload.mesures:
            code = m.code_capteur
            if code and code in by_code:
                items.append(
                    MesureIngestItem(
                        code_capteur=code, valeur=m.valeur, qualite=m.qualite
                    )
                )
                continue
            if m.type_capteur is not None:
                candidates = by_type.get(m.type_capteur.value) or []
                if not candidates:
                    raise BadRequestError(
                        f"Aucun capteur {m.type_capteur.value} sur cette station"
                    )
                items.append(
                    MesureIngestItem(
                        code_capteur=candidates[0].code_capteur,
                        valeur=m.valeur,
                        qualite=m.qualite,
                    )
                )
                continue
            raise BadRequestError(
                "Chaque mesure doit fournir code_capteur ou type_capteur"
            )

        # dedupe codes (keep last)
        seen: Dict[str, MesureIngestItem] = {}
        for it in items:
            seen[it.code_capteur] = it

        lot_req = LotIngestRequest(
            identifiant_lot=payload.identifiant_lot,
            date_mesure=payload.date_mesure,
            mesures=list(seen.values()),
        )
        return await self.iot.ingest_lot(station, lot_req)

    async def heartbeat(
        self, station: Station, payload: HeartbeatIoTRequest
    ) -> StationResponse:
        station.derniere_activite = datetime.now(timezone.utc).replace(tzinfo=None)
        if station.statut not in (StatutStation.MAINTENANCE, StatutStation.DESACTIVEE):
            station.statut = StatutStation.EN_LIGNE
        if payload.version_firmware:
            station.version_firmware = payload.version_firmware
        if payload.rssi_wifi is not None:
            station.rssi_wifi = payload.rssi_wifi
        if payload.batterie_pct is not None:
            station.batterie_pct = payload.batterie_pct
        if payload.tension_v is not None:
            station.tension_v = payload.tension_v
        if payload.uptime_secondes is not None:
            station.uptime_secondes = payload.uptime_secondes
        if payload.ssid is not None:
            station.ssid = payload.ssid
        if payload.ip_locale is not None:
            station.ip_locale = payload.ip_locale
        self.session.add(HeartbeatStation(
            id_station=station.id_station,
            rssi_wifi=payload.rssi_wifi,
            batterie_pct=payload.batterie_pct,
            tension_v=payload.tension_v,
            uptime_secondes=payload.uptime_secondes,
            version_firmware=payload.version_firmware,
            message=payload.message,
        ))
        if payload.message:
            await self.journaux.add(
                JournalStation(
                    id_station=station.id_station,
                    niveau=NiveauJournal.INFO,
                    type_evenement="HEARTBEAT",
                    message=payload.message,
                )
            )
        await self.session.flush()
        await self.session.refresh(station)
        return StationResponse.model_validate(station)

    async def discovery(
        self, station: Station, payload: CapteurDiscoveryRequest
    ) -> CapteurDiscoveryResponse:
        existing = await self.capteurs.list_by_station(station.id_station)
        by_type_gpio = {
            (c.type_capteur.value, c.gpio or ""): c for c in existing
        }
        used = {c.code_capteur for c in existing}
        counters: dict[str, int] = {}
        crees = mis_a_jour = 0

        for item in payload.capteurs:
            t = item.type_capteur.value
            key = (t, item.gpio or "")
            if key in by_type_gpio:
                cap = by_type_gpio[key]
                if item.modele is not None:
                    cap.modele = item.modele
                if item.unite:
                    cap.unite = item.unite
                mis_a_jour += 1
                continue
            counters[t] = counters.get(t, 0) + 1
            code = item.code_capteur or generate_capteur_code(t, counters[t] + len(existing))
            base = code
            n = 1
            while code in used:
                n += 1
                code = f"{base}-{n}"
            used.add(code)
            cap = Capteur(
                id_station=station.id_station,
                code_capteur=code,
                type_capteur=item.type_capteur,
                modele=item.modele,
                unite=item.unite,
                gpio=item.gpio,
                statut=StatutCapteur.ACTIF,
            )
            await self.capteurs.add(cap)
            crees += 1

        total = len(await self.capteurs.list_by_station(station.id_station))
        return CapteurDiscoveryResponse(
            id_station=station.id_station,
            crees=crees,
            mis_a_jour=mis_a_jour,
            total=total,
        )

    async def event(self, station: Station, payload: EventIoTRequest):
        try:
            niveau = NiveauJournal(payload.niveau)
        except ValueError:
            niveau = NiveauJournal.INFO
        journal = JournalStation(
            id_station=station.id_station,
            niveau=niveau,
            type_evenement=payload.type_evenement[:80],
            message=payload.message,
        )
        return await self.journaux.add(journal)

    async def config(self, station: Station) -> StationConfigIoTResponse:
        caps = await self.capteurs.list_by_station(station.id_station)
        seuils = await self.seuils.list_by_bassin(station.id_bassin, actifs_only=True)
        station_config = (await self.session.execute(
            select(StationConfiguration)
            .where(StationConfiguration.id_station == station.id_station, StationConfiguration.est_active.is_(True))
            .order_by(StationConfiguration.version.desc())
            .limit(1)
        )).scalar_one_or_none()
        deployment = (await self.session.execute(
            select(ConfigurationDeployment)
            .where(ConfigurationDeployment.id_station == station.id_station)
            .order_by(ConfigurationDeployment.id_deploiement.desc())
            .limit(1)
        )).scalar_one_or_none()
        if deployment and deployment.statut == "PENDING":
            deployment.statut = "SENT"
            deployment.date_envoi = datetime.now(timezone.utc).replace(tzinfo=None)
            await self.session.flush()

        return StationConfigIoTResponse(
            id_station=station.id_station,
            identifiant_station=station.identifiant_station,
            nom=station.nom,
            id_bassin=station.id_bassin,
            configuration_bassin_version=deployment.version_configuration_bassin if deployment else station.configuration_version_appliquee,
            configuration_station_version=station_config.version if station_config else None,
            id_deploiement=deployment.id_deploiement if deployment else None,
            intervalle_mesure_sec=station_config.intervalle_mesure_sec if station_config else 60,
            intervalle_upload_sec=station_config.intervalle_upload_sec if station_config else 300,
            intervalle_heartbeat_sec=station_config.intervalle_heartbeat_sec if station_config else 30,
            timezone=station_config.timezone if station_config else "Africa/Douala",
            capteurs=[
                {
                    "code_capteur": c.code_capteur,
                    "type_capteur": c.type_capteur.value,
                    "unite": c.unite,
                    "gpio": c.gpio,
                    "statut": c.statut.value,
                }
                for c in caps
            ],
            seuils=[
                {
                    "type_parametre": s.type_parametre.value,
                    "avertissement_min": s.avertissement_min,
                    "avertissement_max": s.avertissement_max,
                    "critique_min": s.critique_min,
                    "critique_max": s.critique_max,
                    "unite": s.unite,
                }
                for s in seuils
            ],
            serveur_time_utc=datetime.now(timezone.utc).replace(tzinfo=None),
        )

    async def configuration_ack(self, station: Station, *, version: int, statut: str, erreur: str | None = None) -> dict:
        deployment = (await self.session.execute(
            select(ConfigurationDeployment)
            .where(
                ConfigurationDeployment.id_station == station.id_station,
                ConfigurationDeployment.version_configuration_bassin == version,
            )
            .order_by(ConfigurationDeployment.id_deploiement.desc())
            .limit(1)
        )).scalar_one_or_none()
        if deployment is None:
            raise BadRequestError("Aucun déploiement correspondant à cette version de configuration")
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        deployment.statut = statut
        deployment.erreur = erreur
        if statut == "RECEIVED":
            deployment.date_reception = now
        elif statut == "APPLIED":
            deployment.date_reception = deployment.date_reception or now
            deployment.date_application = now
        elif statut == "ACKNOWLEDGED":
            deployment.date_reception = deployment.date_reception or now
            deployment.date_application = deployment.date_application or now
            deployment.date_ack = now
            station.configuration_version_appliquee = version
            station.derniere_sync_configuration = now
        await self.session.flush()
        return {"id_deploiement": deployment.id_deploiement, "statut": deployment.statut, "version_configuration_bassin": version}
