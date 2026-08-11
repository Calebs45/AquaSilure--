"""Appairage station : code d'activation propriétaire ↔ claim ESP32."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import List, Optional, Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import BadRequestError, ConflictError, NotFoundError, ValidationAppError
from app.models.capteur import Capteur
from app.models.enums import (
    StatutCapteur,
    StatutInvitationStation,
    StatutStation,
)
from app.models.invitation_station import InvitationStation
from app.models.installation_iot import ConfigurationDeployment, InstallationTechnique, StationConfiguration
from app.models.referentiel import ConfigurationBassin
from app.models.station import Station
from app.models.utilisateur import Utilisateur
from app.repositories.bassin_repo import BassinRepository
from app.repositories.station_repo import CapteurRepository, StationRepository
from app.schemas.iot_device import (
    CapteurDiscoveryItem,
    StationRegisterRequest,
    StationRegisterResponse,
)
from app.schemas.metier import InvitationStationCreate, InvitationStationResponse
from app.security.security import generate_api_key, hash_api_key
from app.services.audit_service import AuditService
from app.services.authorization_service import AuthorizationService
from app.services.notification_service import NotificationService
from app.utils.codes import (
    generate_activation_code,
    generate_capteur_code,
    generate_station_identifiant,
)


class PairingService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.authz = AuthorizationService(session)
        self.bassins = BassinRepository(session)
        self.stations = StationRepository(session)
        self.capteurs = CapteurRepository(session)
        self.audit = AuditService(session)
        self.notifications = NotificationService(session)

    async def create_invitation(
        self,
        user: Utilisateur,
        data: InvitationStationCreate,
        *,
        ip_adresse: Optional[str] = None,
    ) -> InvitationStationResponse:
        bassin = await self.bassins.get(data.id_bassin)
        if bassin is None:
            raise NotFoundError("Bassin introuvable")
        await self.authz.can_manage_bassin(user, bassin.id_exploitation)

        active_config_result = await self.session.execute(
            select(ConfigurationBassin).where(
                ConfigurationBassin.id_bassin == bassin.id_bassin,
                ConfigurationBassin.est_active.is_(True),
            ).limit(1)
        )
        active_config = active_config_result.scalar_one_or_none()
        if active_config is None:
            raise ValidationAppError(
                "Le bassin doit disposer d'une configuration biologique active avant l'installation d'une station"
            )
        if bassin.statut_operationnel not in {"READY_FOR_INSTALLATION", "INSTALLATION_PENDING"}:
            raise ValidationAppError(
                "Le bassin n'est pas prêt pour l'installation. Générez et validez d'abord sa configuration"
            )

        # expire after N hours
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        code = generate_activation_code()
        # ensure uniqueness
        for _ in range(5):
            exists = await self.session.execute(
                select(InvitationStation).where(
                    InvitationStation.code_activation == code
                )
            )
            if exists.scalar_one_or_none() is None:
                break
            code = generate_activation_code()

        inv = InvitationStation(
            id_bassin=data.id_bassin,
            id_utilisateur_createur=user.id_utilisateur,
            code_activation=code,
            statut=StatutInvitationStation.EN_ATTENTE,
            date_expiration=now + timedelta(hours=data.duree_heures),
        )
        self.session.add(inv)
        bassin.statut_operationnel = "INSTALLATION_PENDING"
        await self.session.flush()
        installation = InstallationTechnique(
            id_bassin=bassin.id_bassin,
            id_invitation=inv.id_invitation,
            id_configuration_bassin=active_config.id_configuration_bassin,
            statut="PENDING",
        )
        self.session.add(installation)
        await self.session.flush()
        await self.session.refresh(inv)

        await self.audit.log(
            action="STATION_INVITE_CREATE",
            entite="InvitationStation",
            id_exploitation=bassin.id_exploitation,
            id_acteur=user.id_utilisateur,
            nouvelle_valeur={"code": code, "id_bassin": data.id_bassin},
            ip_adresse=ip_adresse,
        )
        return InvitationStationResponse(
            id_invitation=inv.id_invitation,
            id_bassin=inv.id_bassin,
            code_activation=inv.code_activation,
            statut=inv.statut.value,
            date_expiration=inv.date_expiration,
            date_creation=inv.date_creation,
        )

    async def list_invitations(
        self, user: Utilisateur, id_bassin: int
    ) -> List[InvitationStationResponse]:
        bassin = await self.bassins.get(id_bassin)
        if bassin is None:
            raise NotFoundError("Bassin introuvable")
        await self.authz.can_read(user, bassin.id_exploitation)
        result = await self.session.execute(
            select(InvitationStation)
            .where(InvitationStation.id_bassin == id_bassin)
            .order_by(InvitationStation.date_creation.desc())
        )
        items = result.scalars().all()
        return [
            InvitationStationResponse(
                id_invitation=i.id_invitation,
                id_bassin=i.id_bassin,
                code_activation=i.code_activation,
                statut=i.statut.value,
                date_expiration=i.date_expiration,
                date_creation=i.date_creation,
            )
            for i in items
        ]

    async def cancel_invitation(
        self, user: Utilisateur, id_invitation: int
    ) -> InvitationStationResponse:
        inv = await self.session.get(InvitationStation, id_invitation)
        if inv is None:
            raise NotFoundError("Invitation introuvable")
        bassin = await self.bassins.get(inv.id_bassin)
        if bassin is None:
            raise NotFoundError("Bassin introuvable")
        await self.authz.can_manage_bassin(user, bassin.id_exploitation)
        if inv.statut != StatutInvitationStation.EN_ATTENTE:
            raise BadRequestError("Seule une invitation en attente peut être annulée")
        inv.statut = StatutInvitationStation.ANNULE
        await self.session.flush()
        await self.session.refresh(inv)
        return InvitationStationResponse(
            id_invitation=inv.id_invitation,
            id_bassin=inv.id_bassin,
            code_activation=inv.code_activation,
            statut=inv.statut.value,
            date_expiration=inv.date_expiration,
            date_creation=inv.date_creation,
        )

    async def register_station(
        self, payload: StationRegisterRequest
    ) -> StationRegisterResponse:
        """Claim ESP32 — pas d'auth utilisateur, code d'activation requis."""
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        result = await self.session.execute(
            select(InvitationStation).where(
                InvitationStation.code_activation == payload.code_activation
            )
        )
        inv = result.scalar_one_or_none()
        if inv is None:
            raise NotFoundError("Code d'activation invalide")
        if inv.statut != StatutInvitationStation.EN_ATTENTE:
            raise ConflictError(f"Code déjà {inv.statut.value.lower()}")
        if inv.date_expiration < now:
            inv.statut = StatutInvitationStation.EXPIRE
            await self.session.flush()
            raise BadRequestError("Code d'activation expiré")

        # Uniqueness hardware
        if payload.numero_serie:
            clash = await self.session.execute(
                select(Station).where(Station.numero_serie == payload.numero_serie)
            )
            if clash.scalar_one_or_none():
                raise ConflictError("Numéro de série déjà enregistré")
        if payload.adresse_mac:
            clash = await self.session.execute(
                select(Station).where(Station.adresse_mac == payload.adresse_mac)
            )
            if clash.scalar_one_or_none():
                raise ConflictError("Adresse MAC déjà enregistrée")

        plain_key = generate_api_key()
        identifiant = generate_station_identifiant(payload.numero_serie)
        nom = payload.nom_suggere or f"Station {payload.numero_serie[-6:]}"

        station = Station(
            id_bassin=inv.id_bassin,
            identifiant_station=identifiant,
            numero_serie=payload.numero_serie,
            adresse_mac=payload.adresse_mac,
            nom=nom.strip(),
            cle_api_hash=hash_api_key(plain_key),
            version_firmware=payload.version_firmware,
            statut=StatutStation.EN_LIGNE,
            derniere_activite=now,
            date_installation=now.date(),
        )
        station = await self.stations.add(station)

        created = await self._upsert_capteurs(station, payload.capteurs)

        inv.statut = StatutInvitationStation.UTILISE
        inv.id_station = station.id_station
        inv.date_utilisation = now
        bassin = await self.bassins.get(inv.id_bassin)
        if bassin is not None:
            bassin.statut_operationnel = "INSTALLING"

        installation = (await self.session.execute(
            select(InstallationTechnique).where(InstallationTechnique.id_invitation == inv.id_invitation)
        )).scalar_one_or_none()
        configuration = None
        if installation is not None:
            installation.id_station = station.id_station
            installation.statut = "STATION_ASSOCIATED"
            installation.date_debut = installation.date_debut or now
            if installation.id_configuration_bassin:
                configuration = await self.session.get(ConfigurationBassin, installation.id_configuration_bassin)

        station_configuration = StationConfiguration(
            id_station=station.id_station,
            version=1,
            intervalle_mesure_sec=60,
            intervalle_upload_sec=300,
            intervalle_heartbeat_sec=30,
            timezone="Africa/Douala",
            est_active=True,
        )
        self.session.add(station_configuration)
        await self.session.flush()
        if configuration is not None:
            self.session.add(ConfigurationDeployment(
                id_station=station.id_station,
                id_configuration_bassin=configuration.id_configuration_bassin,
                id_configuration_station=station_configuration.id_configuration_station,
                version_configuration_bassin=configuration.version,
                statut="PENDING",
            ))
        await self.session.flush()

        await self.audit.log(
            action="STATION_REGISTER_IOT",
            entite="Station",
            id_cible=None,
            nouvelle_valeur={
                "id_station": station.id_station,
                "identifiant": identifiant,
                "numero_serie": payload.numero_serie,
                "capteurs": created,
            },
        )

        # Notify creator if known
        if inv.id_utilisateur_createur:
            await self.notifications.notify(
                id_utilisateur=inv.id_utilisateur_createur,
                id_exploitation=None,
                type_notification="STATION_PAIRED",
                titre="Station connectée",
                message=f"La station « {station.nom} » a été appairée avec succès.",
            )

        return StationRegisterResponse(
            id_station=station.id_station,
            identifiant_station=station.identifiant_station,
            api_key=plain_key,
            id_bassin=station.id_bassin,
            nom=station.nom,
            capteurs_crees=created,
        )

    async def _upsert_capteurs(
        self, station: Station, items: Sequence[CapteurDiscoveryItem]
    ) -> int:
        existing = await self.capteurs.list_by_station(station.id_station)
        used_codes = {c.code_capteur for c in existing}
        counters: dict[str, int] = {}
        created = 0
        for item in items:
            t = item.type_capteur.value
            counters[t] = counters.get(t, 0) + 1
            code = item.code_capteur or generate_capteur_code(t, counters[t])
            # ensure unique on station
            base = code
            n = 1
            while code in used_codes:
                n += 1
                code = f"{base}-{n}"
            used_codes.add(code)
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
            created += 1
        return created
