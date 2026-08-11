"""Station IoT and capteur management."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Sequence, Tuple

from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies.deps import ensure_exploitation_access
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.security.security import generate_api_key, hash_api_key
from app.models.capteur import Capteur
from app.models.enums import NiveauJournal, RoleMembre, StatutStation
from app.models.journal_station import JournalStation
from app.models.station import Station
from app.models.utilisateur import Utilisateur
from app.repositories.bassin_repo import BassinRepository
from app.repositories.station_repo import CapteurRepository, JournalRepository, StationRepository
from app.schemas.capteur import CapteurCreate, CapteurUpdate
from app.schemas.station import StationCreate, StationHeartbeatRequest, StationUpdate


class StationService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.stations = StationRepository(session)
        self.capteurs = CapteurRepository(session)
        self.journaux = JournalRepository(session)
        self.bassins = BassinRepository(session)

    async def _bassin_access(self, user: Utilisateur, id_bassin: int, write: bool = False):
        bassin = await self.bassins.get(id_bassin)
        if bassin is None:
            raise NotFoundError("Bassin introuvable")
        roles = None
        if write:
            roles = [
                RoleMembre.PROPRIETAIRE,
                RoleMembre.GESTIONNAIRE,
                RoleMembre.TECHNICIEN,
            ]
        await ensure_exploitation_access(
            self.session, bassin.id_exploitation, user, allowed_roles=roles
        )
        return bassin

    async def create(
        self, user: Utilisateur, data: StationCreate
    ) -> Tuple[Station, str]:
        await self._bassin_access(user, data.id_bassin, write=True)
        existing = await self.stations.get_by_identifiant(data.identifiant_station)
        if existing is not None:
            raise ConflictError("identifiant_station déjà utilisé")

        plain_key = generate_api_key()
        station = Station(
            id_bassin=data.id_bassin,
            identifiant_station=data.identifiant_station.strip(),
            nom=data.nom.strip(),
            cle_api_hash=hash_api_key(plain_key),
            version_firmware=data.version_firmware,
            statut=StatutStation.HORS_LIGNE,
            date_installation=data.date_installation,
        )
        station = await self.stations.add(station)
        return station, plain_key

    async def rotate_api_key(self, user: Utilisateur, id_station: int) -> Tuple[Station, str]:
        station = await self.stations.get(id_station)
        if station is None:
            raise NotFoundError("Station introuvable")
        await self._bassin_access(user, station.id_bassin, write=True)
        plain_key = generate_api_key()
        station.cle_api_hash = hash_api_key(plain_key)
        await self.session.flush()
        await self.session.refresh(station)
        return station, plain_key

    async def list_by_bassin(self, user: Utilisateur, id_bassin: int) -> Sequence[Station]:
        await self._bassin_access(user, id_bassin, write=False)
        return await self.stations.list_by_bassin(id_bassin)

    async def get(self, user: Utilisateur, id_station: int) -> Station:
        station = await self.stations.get(id_station)
        if station is None:
            raise NotFoundError("Station introuvable")
        await self._bassin_access(user, station.id_bassin, write=False)
        return station

    async def update(self, user: Utilisateur, id_station: int, data: StationUpdate) -> Station:
        station = await self.stations.get(id_station)
        if station is None:
            raise NotFoundError("Station introuvable")
        await self._bassin_access(user, station.id_bassin, write=True)
        if data.nom is not None:
            station.nom = data.nom.strip()
        if data.version_firmware is not None:
            station.version_firmware = data.version_firmware
        if data.statut is not None:
            station.statut = data.statut
        if data.date_installation is not None:
            station.date_installation = data.date_installation
        await self.session.flush()
        await self.session.refresh(station)
        return station

    async def heartbeat(self, station: Station, data: StationHeartbeatRequest) -> Station:
        station.derniere_activite = datetime.now(timezone.utc).replace(tzinfo=None)
        if station.statut not in (StatutStation.MAINTENANCE, StatutStation.DESACTIVEE):
            station.statut = StatutStation.EN_LIGNE
        if data.version_firmware:
            station.version_firmware = data.version_firmware
        if data.message:
            journal = JournalStation(
                id_station=station.id_station,
                niveau=NiveauJournal.INFO,
                type_evenement="HEARTBEAT",
                message=data.message,
            )
            await self.journaux.add(journal)
        await self.session.flush()
        await self.session.refresh(station)
        return station

    # ---- Capteurs ----

    async def create_capteur(self, user: Utilisateur, data: CapteurCreate) -> Capteur:
        station = await self.stations.get(data.id_station)
        if station is None:
            raise NotFoundError("Station introuvable")
        await self._bassin_access(user, station.id_bassin, write=True)
        clash = await self.capteurs.get_by_station_code(data.id_station, data.code_capteur)
        if clash is not None:
            raise ConflictError("code_capteur déjà utilisé sur cette station")
        capteur = Capteur(
            id_station=data.id_station,
            code_capteur=data.code_capteur.strip(),
            type_capteur=data.type_capteur,
            modele=data.modele,
            unite=data.unite,
            gpio=data.gpio,
            statut=data.statut,
        )
        return await self.capteurs.add(capteur)

    async def list_capteurs(self, user: Utilisateur, id_station: int) -> Sequence[Capteur]:
        station = await self.get(user, id_station)
        return await self.capteurs.list_by_station(station.id_station)

    async def update_capteur(
        self, user: Utilisateur, id_capteur: int, data: CapteurUpdate
    ) -> Capteur:
        capteur = await self.capteurs.get(id_capteur)
        if capteur is None:
            raise NotFoundError("Capteur introuvable")
        station = await self.stations.get(capteur.id_station)
        if station is None:
            raise NotFoundError("Station introuvable")
        await self._bassin_access(user, station.id_bassin, write=True)
        if data.code_capteur is not None:
            capteur.code_capteur = data.code_capteur.strip()
        if data.modele is not None:
            capteur.modele = data.modele
        if data.unite is not None:
            capteur.unite = data.unite
        if data.gpio is not None:
            capteur.gpio = data.gpio
        if data.statut is not None:
            capteur.statut = data.statut
        if data.date_calibrage is not None:
            capteur.date_calibrage = data.date_calibrage
        await self.session.flush()
        await self.session.refresh(capteur)
        return capteur

    async def list_journaux(
        self, user: Utilisateur, id_station: int, offset: int = 0, limit: int = 50
    ) -> Sequence[JournalStation]:
        await self.get(user, id_station)
        return await self.journaux.list_by_station(id_station, offset=offset, limit=limit)

    async def add_journal_from_station(
        self, station: Station, niveau: str, type_evenement: str, message: str
    ) -> JournalStation:
        try:
            niv = NiveauJournal(niveau)
        except ValueError:
            niv = NiveauJournal.INFO
        journal = JournalStation(
            id_station=station.id_station,
            niveau=niv,
            type_evenement=type_evenement[:80],
            message=message,
        )
        return await self.journaux.add(journal)
