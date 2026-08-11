"""Biological catalog and versioned basin configuration services (v1.4)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Sequence

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import ConflictError, NotFoundError, ValidationAppError
from app.models.bassin import Bassin
from app.models.enums import TypeCapteur
from app.models.referentiel import (
    ConfigurationBassin,
    ConfigurationBassinParametre,
    Espece,
    HistoriqueConfiguration,
    ParametreReference,
    TypeParametre,
)
from app.models.seuil import Seuil
from app.models.utilisateur import Utilisateur
from app.schemas.referentiel import (
    ConfigurationGenerateRequest,
    ConfigurationParametreInput,
    ConfigurationUpdateRequest,
    EspeceCreate,
    EspeceUpdate,
    ParametreReferenceCreate,
)
from app.services.authorization_service import AuthorizationService


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class SpeciesService:
    """Read catalog for all authenticated users; writes are technician bootstrap operations."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.authz = AuthorizationService(session)

    async def list_species(self, *, actifs_only: bool = True) -> Sequence[Espece]:
        stmt = select(Espece).order_by(Espece.nom_commun)
        if actifs_only:
            stmt = stmt.where(Espece.est_actif.is_(True))
        return list((await self.session.execute(stmt)).scalars().all())

    async def get_species(self, id_espece: int) -> Espece:
        entity = await self.session.get(Espece, id_espece)
        if entity is None:
            raise NotFoundError("Espèce introuvable")
        return entity

    async def create_species(self, user: Utilisateur, data: EspeceCreate) -> Espece:
        # Until ADMIN_AQUASILURE is deployed, catalog curation is explicitly restricted
        # to the AquaSilure technical team rather than farm owners.
        self.authz.require_technicien_plateforme(user)
        duplicate = await self.session.execute(
            select(Espece).where((Espece.code == data.code.upper().strip()) | (Espece.nom_scientifique == data.nom_scientifique.strip()))
        )
        if duplicate.scalar_one_or_none() is not None:
            raise ConflictError("Une espèce avec ce code ou ce nom scientifique existe déjà")
        entity = Espece(
            code=data.code.upper().strip(),
            nom_scientifique=data.nom_scientifique.strip(),
            nom_commun=data.nom_commun.strip(),
            famille=data.famille.strip() if data.famille else None,
            description=data.description,
            image_url=data.image_url,
            statut_validation=data.statut_validation,
            est_actif=data.est_actif,
        )
        self.session.add(entity)
        await self.session.flush()
        await self.session.refresh(entity)
        return entity

    async def update_species(self, user: Utilisateur, id_espece: int, data: EspeceUpdate) -> Espece:
        self.authz.require_technicien_plateforme(user)
        entity = await self.get_species(id_espece)
        for field in ("nom_commun", "famille", "description", "image_url", "statut_validation", "est_actif"):
            value = getattr(data, field)
            if value is not None:
                setattr(entity, field, value.strip() if isinstance(value, str) else value)
        await self.session.flush()
        await self.session.refresh(entity)
        return entity

    async def list_references(self, id_espece: int, *, actifs_only: bool = True) -> Sequence[ParametreReference]:
        await self.get_species(id_espece)
        stmt = (
            select(ParametreReference)
            .options(selectinload(ParametreReference.type_parametre))
            .where(ParametreReference.id_espece == id_espece)
            .order_by(ParametreReference.id_type_parametre, ParametreReference.version.desc())
        )
        if actifs_only:
            stmt = stmt.where(ParametreReference.est_actif.is_(True))
        return list((await self.session.execute(stmt)).scalars().all())

    async def create_reference(self, user: Utilisateur, data: ParametreReferenceCreate) -> ParametreReference:
        self.authz.require_technicien_plateforme(user)
        await self.get_species(data.id_espece)
        type_param = await self.session.get(TypeParametre, data.id_type_parametre)
        if type_param is None:
            raise NotFoundError("Type de paramètre introuvable")
        max_version = await self.session.execute(
            select(func.max(ParametreReference.version)).where(
                ParametreReference.id_espece == data.id_espece,
                ParametreReference.id_type_parametre == data.id_type_parametre,
            )
        )
        entity = ParametreReference(
            **data.model_dump(),
            version=(max_version.scalar_one_or_none() or 0) + 1,
        )
        self.session.add(entity)
        await self.session.flush()
        await self.session.refresh(entity)
        return entity


class BasinConfigurationService:
    """Create immutable configuration versions then synchronize the legacy Seuil contract."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.authz = AuthorizationService(session)

    async def get_active(self, user: Utilisateur, id_bassin: int) -> ConfigurationBassin:
        bassin = await self._get_bassin(user, id_bassin, manage=False)
        result = await self.session.execute(
            select(ConfigurationBassin)
            .options(selectinload(ConfigurationBassin.parametres).selectinload(ConfigurationBassinParametre.type_parametre))
            .where(ConfigurationBassin.id_bassin == bassin.id_bassin, ConfigurationBassin.est_active.is_(True))
            .order_by(ConfigurationBassin.version.desc())
            .limit(1)
        )
        entity = result.scalar_one_or_none()
        if entity is None:
            raise NotFoundError("Aucune configuration active pour ce bassin")
        return entity

    async def get_latest(self, user: Utilisateur, id_bassin: int) -> ConfigurationBassin:
        bassin = await self._get_bassin(user, id_bassin, manage=False)
        result = await self.session.execute(
            select(ConfigurationBassin)
            .options(selectinload(ConfigurationBassin.parametres).selectinload(ConfigurationBassinParametre.type_parametre))
            .where(ConfigurationBassin.id_bassin == bassin.id_bassin)
            .order_by(ConfigurationBassin.version.desc())
            .limit(1)
        )
        entity = result.scalar_one_or_none()
        if entity is None:
            raise NotFoundError("Aucune configuration pour ce bassin")
        return entity

    async def history(self, user: Utilisateur, id_bassin: int) -> Sequence[HistoriqueConfiguration]:
        await self._get_bassin(user, id_bassin, manage=False)
        result = await self.session.execute(
            select(HistoriqueConfiguration)
            .join(ConfigurationBassin, ConfigurationBassin.id_configuration_bassin == HistoriqueConfiguration.id_configuration_bassin)
            .where(ConfigurationBassin.id_bassin == id_bassin)
            .order_by(HistoriqueConfiguration.date_creation.desc())
        )
        return list(result.scalars().all())

    async def generate(self, user: Utilisateur, id_bassin: int, data: ConfigurationGenerateRequest) -> ConfigurationBassin:
        bassin = await self._get_bassin(user, id_bassin, manage=True)
        espece = await self.session.get(Espece, data.id_espece)
        if espece is None or not espece.est_actif:
            raise NotFoundError("Espèce active introuvable")
        refs = list(
            (await self.session.execute(
                select(ParametreReference)
                .options(selectinload(ParametreReference.type_parametre))
                .where(ParametreReference.id_espece == data.id_espece, ParametreReference.est_actif.is_(True))
                .order_by(ParametreReference.id_type_parametre, ParametreReference.version.desc())
            )).scalars().all()
        )
        # Keep only the newest active reference for each parameter type.
        latest: dict[int, ParametreReference] = {}
        for reference in refs:
            latest.setdefault(reference.id_type_parametre, reference)
        if not latest:
            raise ValidationAppError("Cette espèce ne possède aucun paramètre de référence actif")

        inputs = [self._input_from_reference(reference) for reference in latest.values()]
        configuration = await self._create_version(
            bassin=bassin,
            user=user,
            id_espece=espece.id_espece,
            params=inputs,
            motif=data.motif,
            origine="REFERENCE",
        )
        for param in configuration.parametres:
            param.id_parametre_reference = latest[param.id_type_parametre].id_parametre_reference
        bassin.id_espece = espece.id_espece
        bassin.espece = espece.nom_scientifique
        bassin.statut_operationnel = "CONFIGURATION_REQUIRED"
        await self.session.flush()
        return configuration

    async def update(self, user: Utilisateur, id_bassin: int, data: ConfigurationUpdateRequest) -> ConfigurationBassin:
        bassin = await self._get_bassin(user, id_bassin, manage=True)
        if bassin.id_espece is None:
            raise ValidationAppError("Générez d’abord une configuration depuis une espèce")
        return await self._create_version(
            bassin=bassin,
            user=user,
            id_espece=bassin.id_espece,
            params=data.parametres,
            motif=data.motif,
            origine="PERSONNALISEE",
        )

    async def validate(self, user: Utilisateur, id_bassin: int, id_configuration: int, motif: str | None = None) -> ConfigurationBassin:
        bassin = await self._get_bassin(user, id_bassin, manage=True)
        configuration = await self._get_configuration(bassin.id_bassin, id_configuration)
        if configuration.statut != "DRAFT":
            raise ValidationAppError("Seule une configuration brouillon peut être validée")
        configuration.statut = "VALIDATED"
        if motif:
            configuration.motif = motif
        self.session.add(HistoriqueConfiguration(
            id_configuration_bassin=configuration.id_configuration_bassin,
            id_utilisateur=user.id_utilisateur,
            action="CONFIGURATION_VALIDATED",
            motif=motif,
            nouvelle_valeur=json.dumps(self._configuration_payload(configuration), ensure_ascii=False),
        ))
        await self.session.flush()
        return await self._load_configuration(configuration.id_configuration_bassin)

    async def activate(self, user: Utilisateur, id_bassin: int, id_configuration: int, motif: str | None = None) -> ConfigurationBassin:
        bassin = await self._get_bassin(user, id_bassin, manage=True)
        configuration = await self._get_configuration(bassin.id_bassin, id_configuration)
        if configuration.statut != "VALIDATED":
            raise ValidationAppError("La configuration doit être validée avant son activation")

        active_rows = list((await self.session.execute(
            select(ConfigurationBassin)
            .where(ConfigurationBassin.id_bassin == bassin.id_bassin, ConfigurationBassin.est_active.is_(True))
        )).scalars().all())
        for old in active_rows:
            old.est_active = False
            old.statut = "ARCHIVEE"

        configuration.statut = "ACTIVE"
        configuration.est_active = True
        configuration.date_activation = _now()
        if motif:
            configuration.motif = motif
        loaded = await self._load_configuration(configuration.id_configuration_bassin)
        types = {item.id_type_parametre: item for item in (await self.session.execute(
            select(TypeParametre).where(TypeParametre.id_type_parametre.in_([p.id_type_parametre for p in loaded.parametres]))
        )).scalars().all()}
        await self._sync_legacy_thresholds(bassin.id_bassin, loaded.parametres, types)
        bassin.statut_operationnel = "READY_FOR_INSTALLATION"
        self.session.add(HistoriqueConfiguration(
            id_configuration_bassin=configuration.id_configuration_bassin,
            id_utilisateur=user.id_utilisateur,
            action="CONFIGURATION_ACTIVATED",
            motif=motif,
            nouvelle_valeur=json.dumps(self._configuration_payload(loaded), ensure_ascii=False),
        ))
        await self.session.flush()
        return await self._load_configuration(configuration.id_configuration_bassin)

    async def _get_configuration(self, id_bassin: int, id_configuration: int) -> ConfigurationBassin:
        result = await self.session.execute(
            select(ConfigurationBassin)
            .options(selectinload(ConfigurationBassin.parametres).selectinload(ConfigurationBassinParametre.type_parametre))
            .where(
                ConfigurationBassin.id_configuration_bassin == id_configuration,
                ConfigurationBassin.id_bassin == id_bassin,
            )
        )
        entity = result.scalar_one_or_none()
        if entity is None:
            raise NotFoundError("Configuration introuvable pour ce bassin")
        return entity

    async def _load_configuration(self, id_configuration: int) -> ConfigurationBassin:
        result = await self.session.execute(
            select(ConfigurationBassin)
            .options(selectinload(ConfigurationBassin.parametres).selectinload(ConfigurationBassinParametre.type_parametre))
            .where(ConfigurationBassin.id_configuration_bassin == id_configuration)
        )
        return result.scalar_one()

    async def _get_bassin(self, user: Utilisateur, id_bassin: int, *, manage: bool) -> Bassin:
        bassin = await self.session.get(Bassin, id_bassin)
        if bassin is None:
            raise NotFoundError("Bassin introuvable")
        if manage:
            await self.authz.can_manage_parametres_bassin(user, bassin.id_exploitation)
        else:
            await self.authz.can_read(user, bassin.id_exploitation)
        return bassin

    @staticmethod
    def _input_from_reference(reference: ParametreReference) -> ConfigurationParametreInput:
        return ConfigurationParametreInput(
            id_type_parametre=reference.id_type_parametre,
            unite=reference.unite,
            minimum=reference.minimum,
            maximum=reference.maximum,
            optimum_min=reference.optimum_min,
            optimum_max=reference.optimum_max,
            avertissement_min=reference.avertissement_min,
            avertissement_max=reference.avertissement_max,
            critique_min=reference.critique_min,
            critique_max=reference.critique_max,
        )

    async def _create_version(
        self,
        *,
        bassin: Bassin,
        user: Utilisateur,
        id_espece: int,
        params: Sequence[ConfigurationParametreInput],
        motif: str | None,
        origine: str,
    ) -> ConfigurationBassin:
        type_ids = {item.id_type_parametre for item in params}
        existing_types = list(
            (await self.session.execute(select(TypeParametre).where(TypeParametre.id_type_parametre.in_(type_ids)))).scalars().all()
        )
        by_id = {item.id_type_parametre: item for item in existing_types}
        if len(by_id) != len(type_ids):
            raise NotFoundError("Un type de paramètre est introuvable")

        previous = list(
            (await self.session.execute(
                select(ConfigurationBassin)
                .options(selectinload(ConfigurationBassin.parametres))
                .where(ConfigurationBassin.id_bassin == bassin.id_bassin, ConfigurationBassin.est_active.is_(True))
            )).scalars().all()
        )

        version_result = await self.session.execute(
            select(func.max(ConfigurationBassin.version)).where(ConfigurationBassin.id_bassin == bassin.id_bassin)
        )
        configuration = ConfigurationBassin(
            id_bassin=bassin.id_bassin,
            id_espece=id_espece,
            id_utilisateur_createur=user.id_utilisateur,
            version=(version_result.scalar_one_or_none() or 0) + 1,
            statut="DRAFT",
            origine=origine,
            motif=motif,
            est_active=False,
            date_activation=None,
        )
        self.session.add(configuration)
        await self.session.flush()

        previous_payload = self._configuration_payload(previous[0]) if previous else None
        param_models: list[ConfigurationBassinParametre] = []
        for item in params:
            model = ConfigurationBassinParametre(
                configuration=configuration,
                id_type_parametre=item.id_type_parametre,
                unite=item.unite,
                minimum=item.minimum,
                maximum=item.maximum,
                optimum_min=item.optimum_min,
                optimum_max=item.optimum_max,
                avertissement_min=item.avertissement_min,
                avertissement_max=item.avertissement_max,
                critique_min=item.critique_min,
                critique_max=item.critique_max,
                est_actif=item.est_actif,
            )
            self.session.add(model)
            param_models.append(model)
        await self.session.flush()

        self.session.add(
            HistoriqueConfiguration(
                id_configuration_bassin=configuration.id_configuration_bassin,
                id_utilisateur=user.id_utilisateur,
                action="CONFIGURATION_GENERATED" if origine == "REFERENCE" else "CONFIGURATION_CUSTOMIZED",
                motif=motif,
                ancienne_valeur=json.dumps(previous_payload, ensure_ascii=False) if previous_payload else None,
                nouvelle_valeur=json.dumps(self._configuration_payload(configuration, param_models), ensure_ascii=False),
            )
        )
        await self.session.flush()
        result = await self.session.execute(
            select(ConfigurationBassin)
            .options(selectinload(ConfigurationBassin.parametres).selectinload(ConfigurationBassinParametre.type_parametre))
            .where(ConfigurationBassin.id_configuration_bassin == configuration.id_configuration_bassin)
        )
        return result.scalar_one()

    async def _sync_legacy_thresholds(
        self,
        id_bassin: int,
        params: Sequence[ConfigurationBassinParametre],
        types: dict[int, TypeParametre],
    ) -> None:
        for param in params:
            legacy_code = types[param.id_type_parametre].code_capteur_legacy
            if not legacy_code:
                continue
            try:
                legacy_type = TypeCapteur(legacy_code)
            except ValueError:
                continue
            result = await self.session.execute(
                select(Seuil).where(Seuil.id_bassin == id_bassin, Seuil.type_parametre == legacy_type)
            )
            seuil = result.scalar_one_or_none()
            if seuil is None:
                seuil = Seuil(id_bassin=id_bassin, type_parametre=legacy_type, unite=param.unite)
                self.session.add(seuil)
            seuil.avertissement_min = param.avertissement_min
            seuil.avertissement_max = param.avertissement_max
            seuil.critique_min = param.critique_min
            seuil.critique_max = param.critique_max
            seuil.unite = param.unite
            seuil.est_actif = param.est_actif
        await self.session.flush()

    @staticmethod
    def _configuration_payload(
        configuration: ConfigurationBassin,
        params: Sequence[ConfigurationBassinParametre] | None = None,
    ) -> dict:
        return {
            "id_configuration_bassin": configuration.id_configuration_bassin,
            "version": configuration.version,
            "id_espece": configuration.id_espece,
            "origine": configuration.origine,
            "parametres": [
                {
                    "id_type_parametre": item.id_type_parametre,
                    "unite": item.unite,
                    "minimum": item.minimum,
                    "maximum": item.maximum,
                    "avertissement_min": item.avertissement_min,
                    "avertissement_max": item.avertissement_max,
                    "critique_min": item.critique_min,
                    "critique_max": item.critique_max,
                }
                for item in (params if params is not None else (configuration.parametres or []))
            ],
        }
