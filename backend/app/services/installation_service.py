"""Technician-facing installation lifecycle and configuration deployment service."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional, Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError, ValidationAppError
from app.models.bassin import Bassin
from app.models.exploitation import Exploitation
from app.models.installation_iot import ConfigurationDeployment, InstallationTechnique
from app.models.invitation_station import InvitationStation
from app.models.referentiel import ConfigurationBassin
from app.models.station import Station
from app.models.utilisateur import Utilisateur
from app.schemas.installation import InstallationCompleteRequest, InstallationResponse, InstallationStartRequest
from app.services.authorization_service import AuthorizationService


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class InstallationService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.authz = AuthorizationService(session)

    async def list_installations(self, user: Utilisateur, statut: Optional[str] = None) -> Sequence[InstallationResponse]:
        self.authz.require_technicien_plateforme(user)
        stmt = select(InstallationTechnique).order_by(InstallationTechnique.date_creation.desc())
        if statut:
            stmt = stmt.where(InstallationTechnique.statut == statut)
        rows = list((await self.session.execute(stmt)).scalars().all())
        return [await self._response(row) for row in rows]

    async def get_installation(self, user: Utilisateur, id_installation: int) -> InstallationResponse:
        self.authz.require_technicien_plateforme(user)
        entity = await self._get(id_installation)
        return await self._response(entity)

    async def start(self, user: Utilisateur, id_installation: int, data: InstallationStartRequest) -> InstallationResponse:
        self.authz.require_technicien_plateforme(user)
        entity = await self._get(id_installation)
        if entity.statut not in {"PENDING", "ASSIGNED"}:
            raise ConflictError("Cette installation ne peut plus être démarrée")
        entity.statut = "IN_PROGRESS"
        entity.id_technicien = user.id_utilisateur
        entity.date_debut = _now()
        if data.notes:
            entity.notes = data.notes
        bassin = await self.session.get(Bassin, entity.id_bassin)
        if bassin:
            bassin.statut_operationnel = "INSTALLING"
        await self.session.flush()
        return await self._response(entity)

    async def complete(self, user: Utilisateur, id_installation: int, data: InstallationCompleteRequest) -> InstallationResponse:
        self.authz.require_technicien_plateforme(user)
        entity = await self._get(id_installation)
        if entity.statut not in {"IN_PROGRESS", "STATION_ASSOCIATED", "CONFIG_APPLIED"}:
            raise ConflictError("L'installation doit être démarrée avant sa validation")
        if entity.id_station is None or entity.id_configuration_bassin is None:
            raise ValidationAppError("Station ou configuration bassin manquante")
        deployment = (await self.session.execute(
            select(ConfigurationDeployment).where(
                ConfigurationDeployment.id_station == entity.id_station,
                ConfigurationDeployment.id_configuration_bassin == entity.id_configuration_bassin,
            ).order_by(ConfigurationDeployment.id_deploiement.desc()).limit(1)
        )).scalar_one_or_none()
        if deployment is None or deployment.statut != "ACKNOWLEDGED":
            raise ValidationAppError("La station doit accuser réception de la configuration avant validation")

        entity.statut = "COMPLETED"
        entity.id_technicien = user.id_utilisateur
        entity.date_fin = _now()
        entity.notes = data.notes or entity.notes
        entity.resultat_test_json = data.resultat_test_json
        bassin = await self.session.get(Bassin, entity.id_bassin)
        if bassin:
            bassin.statut_operationnel = "ONLINE"
        await self.session.flush()
        return await self._response(entity)

    async def _get(self, id_installation: int) -> InstallationTechnique:
        entity = await self.session.get(InstallationTechnique, id_installation)
        if entity is None:
            raise NotFoundError("Installation introuvable")
        return entity

    async def _response(self, entity: InstallationTechnique) -> InstallationResponse:
        bassin = await self.session.get(Bassin, entity.id_bassin)
        exp = await self.session.get(Exploitation, bassin.id_exploitation) if bassin else None
        invitation = await self.session.get(InvitationStation, entity.id_invitation) if entity.id_invitation else None
        config = await self.session.get(ConfigurationBassin, entity.id_configuration_bassin) if entity.id_configuration_bassin else None
        return InstallationResponse(
            id_installation=entity.id_installation,
            id_bassin=entity.id_bassin,
            id_invitation=entity.id_invitation,
            id_station=entity.id_station,
            id_technicien=entity.id_technicien,
            id_configuration_bassin=entity.id_configuration_bassin,
            statut=entity.statut,
            notes=entity.notes,
            resultat_test_json=entity.resultat_test_json,
            date_debut=entity.date_debut,
            date_fin=entity.date_fin,
            date_creation=entity.date_creation,
            nom_bassin=bassin.nom if bassin else None,
            nom_exploitation=exp.nom if exp else None,
            code_installation=invitation.code_activation if invitation else None,
            configuration_version=config.version if config else None,
        )
