"""Surface Technicien AquaSilure — maintenance matérielle multi-fermes."""

from __future__ import annotations

from typing import List, Optional, Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import NotFoundError
from app.models.bassin import Bassin
from app.models.capteur import Capteur
from app.models.enums import StatutStation
from app.models.exploitation import Exploitation
from app.models.journal_station import JournalStation
from app.models.station import Station
from app.models.utilisateur import Utilisateur
from app.repositories.station_repo import CapteurRepository, JournalRepository, StationRepository
from app.schemas.tech import (
    CapteurTechResponse,
    CapteurTechUpdate,
    JournalTechResponse,
    RotateKeyResponse,
    StationTechResponse,
    StationTechUpdate,
)
from app.security.security import generate_api_key, hash_api_key
from app.services.audit_service import AuditService
from app.services.authorization_service import AuthorizationService


class TechService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.authz = AuthorizationService(session)
        self.stations = StationRepository(session)
        self.capteurs = CapteurRepository(session)
        self.journaux = JournalRepository(session)
        self.audit = AuditService(session)

    def _guard(self, user: Utilisateur) -> None:
        self.authz.require_technicien_plateforme(user)

    async def list_stations(
        self,
        user: Utilisateur,
        *,
        id_exploitation: Optional[int] = None,
        statut: Optional[StatutStation] = None,
        offset: int = 0,
        limit: int = 50,
    ) -> List[StationTechResponse]:
        self._guard(user)
        stmt = select(Station).options(selectinload(Station.capteurs))
        if id_exploitation is not None:
            stmt = stmt.join(Bassin, Bassin.id_bassin == Station.id_bassin).where(
                Bassin.id_exploitation == id_exploitation
            )
        if statut is not None:
            stmt = stmt.where(Station.statut == statut)
        stmt = stmt.order_by(Station.derniere_activite.desc()).offset(offset).limit(limit)
        result = await self.session.execute(stmt)
        return [self._station_dto(s) for s in result.scalars().unique().all()]

    async def get_station(self, user: Utilisateur, id_station: int) -> StationTechResponse:
        self._guard(user)
        result = await self.session.execute(
            select(Station)
            .options(selectinload(Station.capteurs))
            .where(Station.id_station == id_station)
        )
        station = result.scalar_one_or_none()
        if station is None:
            raise NotFoundError("Station introuvable")
        return self._station_dto(station)

    async def update_station(
        self, user: Utilisateur, id_station: int, data: StationTechUpdate
    ) -> StationTechResponse:
        self._guard(user)
        station = await self.stations.get(id_station)
        if station is None:
            raise NotFoundError("Station introuvable")
        if data.nom is not None:
            station.nom = data.nom.strip()
        if data.statut is not None:
            station.statut = data.statut
        if data.version_firmware is not None:
            station.version_firmware = data.version_firmware
        await self.session.flush()
        await self.audit.log(
            action="TECH_STATION_UPDATE",
            entite="Station",
            id_acteur=user.id_utilisateur,
            nouvelle_valeur=data.model_dump(exclude_unset=True),
        )
        return await self.get_station(user, id_station)

    async def rotate_key(self, user: Utilisateur, id_station: int) -> RotateKeyResponse:
        self._guard(user)
        station = await self.stations.get(id_station)
        if station is None:
            raise NotFoundError("Station introuvable")
        plain = generate_api_key()
        station.cle_api_hash = hash_api_key(plain)
        await self.session.flush()
        await self.audit.log(
            action="TECH_API_KEY_ROTATE",
            entite="Station",
            id_acteur=user.id_utilisateur,
            nouvelle_valeur={"id_station": id_station},
        )
        return RotateKeyResponse(id_station=id_station, api_key=plain)

    async def update_capteur(
        self, user: Utilisateur, id_capteur: int, data: CapteurTechUpdate
    ) -> CapteurTechResponse:
        self._guard(user)
        cap = await self.capteurs.get(id_capteur)
        if cap is None:
            raise NotFoundError("Capteur introuvable")
        if data.modele is not None:
            cap.modele = data.modele
        if data.gpio is not None:
            cap.gpio = data.gpio
        if data.statut is not None:
            cap.statut = data.statut
        if data.date_calibrage is not None:
            cap.date_calibrage = data.date_calibrage
        if data.unite is not None:
            cap.unite = data.unite
        await self.session.flush()
        await self.session.refresh(cap)
        await self.audit.log(
            action="TECH_CAPTEUR_UPDATE",
            entite="Capteur",
            id_acteur=user.id_utilisateur,
            nouvelle_valeur={"id_capteur": id_capteur, **data.model_dump(exclude_unset=True)},
        )
        return CapteurTechResponse.model_validate(cap)

    async def calibrate_capteur(
        self, user: Utilisateur, id_capteur: int
    ) -> CapteurTechResponse:
        from datetime import datetime, timezone

        return await self.update_capteur(
            user,
            id_capteur,
            CapteurTechUpdate(
                date_calibrage=datetime.now(timezone.utc).replace(tzinfo=None)
            ),
        )

    async def list_logs(
        self,
        user: Utilisateur,
        id_station: int,
        *,
        offset: int = 0,
        limit: int = 100,
    ) -> List[JournalTechResponse]:
        self._guard(user)
        station = await self.stations.get(id_station)
        if station is None:
            raise NotFoundError("Station introuvable")
        rows = await self.journaux.list_by_station(id_station, offset=offset, limit=limit)
        return [JournalTechResponse.model_validate(j) for j in rows]

    async def fleet_summary(self, user: Utilisateur) -> dict:
        self._guard(user)
        total = await self.session.execute(select(Station))
        stations = list(total.scalars().all())
        en_ligne = sum(1 for s in stations if s.statut == StatutStation.EN_LIGNE)
        hors = sum(1 for s in stations if s.statut == StatutStation.HORS_LIGNE)
        maint = sum(1 for s in stations if s.statut == StatutStation.MAINTENANCE)
        exp_count = await self.session.execute(select(Exploitation))
        return {
            "exploitations": len(list(exp_count.scalars().all())),
            "stations_total": len(stations),
            "stations_en_ligne": en_ligne,
            "stations_hors_ligne": hors,
            "stations_maintenance": maint,
        }

    def _station_dto(self, s: Station) -> StationTechResponse:
        caps = [
            CapteurTechResponse.model_validate(c)
            for c in (getattr(s, "capteurs", None) or [])
        ]
        return StationTechResponse(
            id_station=s.id_station,
            id_bassin=s.id_bassin,
            identifiant_station=s.identifiant_station,
            numero_serie=s.numero_serie,
            adresse_mac=s.adresse_mac,
            nom=s.nom,
            version_firmware=s.version_firmware,
            statut=s.statut,
            derniere_activite=s.derniere_activite,
            rssi_wifi=s.rssi_wifi,
            date_installation=s.date_installation,
            date_creation=s.date_creation,
            date_modification=s.date_modification,
            capteurs=caps,
        )
