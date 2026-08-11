"""Biological species/reference catalog and versioned basin configuration API."""

from typing import List

from fastapi import APIRouter, Query, status

from app.dependencies.deps import CurrentUser, DbSession
from app.schemas.referentiel import (
    ConfigurationBassinResponse,
    ConfigurationGenerateRequest,
    ConfigurationTransitionRequest,
    ConfigurationUpdateRequest,
    EspeceCreate,
    EspeceResponse,
    EspeceUpdate,
    HistoriqueConfigurationResponse,
    ParametreReferenceCreate,
    ParametreReferenceResponse,
    TypeParametreResponse,
)
from app.services.referentiel_service import BasinConfigurationService, SpeciesService

species_router = APIRouter()
reference_router = APIRouter()
configuration_router = APIRouter()


@species_router.get("", response_model=List[EspeceResponse], summary="Lister les espèces actives")
async def list_species(user: CurrentUser, db: DbSession, actifs_only: bool = Query(True)) -> List[EspeceResponse]:
    _ = user
    return [EspeceResponse.model_validate(item) for item in await SpeciesService(db).list_species(actifs_only=actifs_only)]


@species_router.post("", response_model=EspeceResponse, status_code=status.HTTP_201_CREATED, summary="Créer une espèce (équipe AquaSilure)")
async def create_species(payload: EspeceCreate, user: CurrentUser, db: DbSession) -> EspeceResponse:
    return EspeceResponse.model_validate(await SpeciesService(db).create_species(user, payload))


@species_router.put("/{id_espece}", response_model=EspeceResponse, summary="Modifier une espèce (équipe AquaSilure)")
async def update_species(id_espece: int, payload: EspeceUpdate, user: CurrentUser, db: DbSession) -> EspeceResponse:
    return EspeceResponse.model_validate(await SpeciesService(db).update_species(user, id_espece, payload))


@reference_router.get("/types", response_model=List[TypeParametreResponse], summary="Lister les types de paramètres")
async def list_parameter_types(user: CurrentUser, db: DbSession) -> List[TypeParametreResponse]:
    _ = user
    from sqlalchemy import select
    from app.models.referentiel import TypeParametre

    rows = (await db.execute(select(TypeParametre).where(TypeParametre.est_actif.is_(True)).order_by(TypeParametre.libelle))).scalars().all()
    return [TypeParametreResponse.model_validate(row) for row in rows]


@reference_router.get("/parametres", response_model=List[ParametreReferenceResponse], summary="Références biologiques d'une espèce")
async def list_references(id_espece: int, user: CurrentUser, db: DbSession) -> List[ParametreReferenceResponse]:
    _ = user
    return [ParametreReferenceResponse.model_validate(item) for item in await SpeciesService(db).list_references(id_espece)]


@reference_router.post("/parametres", response_model=ParametreReferenceResponse, status_code=status.HTTP_201_CREATED, summary="Ajouter une référence biologique")
async def create_reference(payload: ParametreReferenceCreate, user: CurrentUser, db: DbSession) -> ParametreReferenceResponse:
    return ParametreReferenceResponse.model_validate(await SpeciesService(db).create_reference(user, payload))


@configuration_router.get("/{id_bassin}/configuration", response_model=ConfigurationBassinResponse, summary="Configuration active du bassin")
async def get_configuration(id_bassin: int, user: CurrentUser, db: DbSession) -> ConfigurationBassinResponse:
    return ConfigurationBassinResponse.model_validate(await BasinConfigurationService(db).get_active(user, id_bassin))


@configuration_router.get("/{id_bassin}/configuration/latest", response_model=ConfigurationBassinResponse, summary="Dernière configuration, y compris brouillon")
async def get_latest_configuration(id_bassin: int, user: CurrentUser, db: DbSession) -> ConfigurationBassinResponse:
    return ConfigurationBassinResponse.model_validate(await BasinConfigurationService(db).get_latest(user, id_bassin))


@configuration_router.post("/{id_bassin}/configuration/generer", response_model=ConfigurationBassinResponse, status_code=status.HTTP_201_CREATED, summary="Générer une configuration brouillon depuis une espèce")
async def generate_configuration(id_bassin: int, payload: ConfigurationGenerateRequest, user: CurrentUser, db: DbSession) -> ConfigurationBassinResponse:
    return ConfigurationBassinResponse.model_validate(await BasinConfigurationService(db).generate(user, id_bassin, payload))


@configuration_router.put("/{id_bassin}/configuration", response_model=ConfigurationBassinResponse, summary="Créer une version personnalisée de la configuration")
async def update_configuration(id_bassin: int, payload: ConfigurationUpdateRequest, user: CurrentUser, db: DbSession) -> ConfigurationBassinResponse:
    return ConfigurationBassinResponse.model_validate(await BasinConfigurationService(db).update(user, id_bassin, payload))


@configuration_router.post("/{id_bassin}/configuration/{id_configuration}/validate", response_model=ConfigurationBassinResponse, summary="Valider une configuration brouillon")
async def validate_configuration(id_bassin: int, id_configuration: int, payload: ConfigurationTransitionRequest, user: CurrentUser, db: DbSession) -> ConfigurationBassinResponse:
    return ConfigurationBassinResponse.model_validate(await BasinConfigurationService(db).validate(user, id_bassin, id_configuration, payload.motif))


@configuration_router.post("/{id_bassin}/configuration/{id_configuration}/activate", response_model=ConfigurationBassinResponse, summary="Activer une configuration validée")
async def activate_configuration(id_bassin: int, id_configuration: int, payload: ConfigurationTransitionRequest, user: CurrentUser, db: DbSession) -> ConfigurationBassinResponse:
    return ConfigurationBassinResponse.model_validate(await BasinConfigurationService(db).activate(user, id_bassin, id_configuration, payload.motif))


@configuration_router.get("/{id_bassin}/configuration/historique", response_model=List[HistoriqueConfigurationResponse], summary="Historique des configurations du bassin")
async def configuration_history(id_bassin: int, user: CurrentUser, db: DbSession) -> List[HistoriqueConfigurationResponse]:
    return [HistoriqueConfigurationResponse.model_validate(item) for item in await BasinConfigurationService(db).history(user, id_bassin)]
