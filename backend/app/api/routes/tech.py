"""API Technicien AquaSilure — maintenance multi-fermes."""

from typing import List, Optional

from fastapi import APIRouter, Query

from app.dependencies.deps import CurrentUser, DbSession
from app.models.enums import StatutStation
from app.schemas.tech import (
    CapteurTechResponse,
    CapteurTechUpdate,
    JournalTechResponse,
    RotateKeyResponse,
    StationTechResponse,
    StationTechUpdate,
)
from app.services.tech_service import TechService

router = APIRouter()


@router.get(
    "/fleet",
    summary="Synthèse parc stations (toutes fermes)",
    tags=["Technicien AquaSilure"],
)
async def fleet_summary(user: CurrentUser, db: DbSession) -> dict:
    return await TechService(db).fleet_summary(user)


@router.get(
    "/stations",
    response_model=List[StationTechResponse],
    summary="Lister les stations (détail matériel)",
    tags=["Technicien AquaSilure"],
)
async def tech_list_stations(
    user: CurrentUser,
    db: DbSession,
    id_exploitation: Optional[int] = Query(None),
    statut: Optional[StatutStation] = Query(None),
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
) -> List[StationTechResponse]:
    return await TechService(db).list_stations(
        user,
        id_exploitation=id_exploitation,
        statut=statut,
        offset=offset,
        limit=limit,
    )


@router.get(
    "/stations/{id_station}",
    response_model=StationTechResponse,
    summary="Détail technique station + capteurs GPIO",
    tags=["Technicien AquaSilure"],
)
async def tech_get_station(
    id_station: int, user: CurrentUser, db: DbSession
) -> StationTechResponse:
    return await TechService(db).get_station(user, id_station)


@router.patch(
    "/stations/{id_station}",
    response_model=StationTechResponse,
    summary="MAJ technique station (statut, firmware, nom)",
    tags=["Technicien AquaSilure"],
)
async def tech_update_station(
    id_station: int,
    payload: StationTechUpdate,
    user: CurrentUser,
    db: DbSession,
) -> StationTechResponse:
    return await TechService(db).update_station(user, id_station, payload)


@router.post(
    "/stations/{id_station}/rotate-key",
    response_model=RotateKeyResponse,
    summary="Régénérer la clé API station",
    tags=["Technicien AquaSilure"],
)
async def tech_rotate_key(
    id_station: int, user: CurrentUser, db: DbSession
) -> RotateKeyResponse:
    return await TechService(db).rotate_key(user, id_station)


@router.get(
    "/stations/{id_station}/logs",
    response_model=List[JournalTechResponse],
    summary="Journaux techniques bruts",
    tags=["Technicien AquaSilure"],
)
async def tech_logs(
    id_station: int,
    user: CurrentUser,
    db: DbSession,
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
) -> List[JournalTechResponse]:
    return await TechService(db).list_logs(
        user, id_station, offset=offset, limit=limit
    )


@router.patch(
    "/capteurs/{id_capteur}",
    response_model=CapteurTechResponse,
    summary="Modifier un capteur (GPIO, modèle, statut)",
    tags=["Technicien AquaSilure"],
)
async def tech_update_capteur(
    id_capteur: int,
    payload: CapteurTechUpdate,
    user: CurrentUser,
    db: DbSession,
) -> CapteurTechResponse:
    return await TechService(db).update_capteur(user, id_capteur, payload)


@router.post(
    "/capteurs/{id_capteur}/calibrate",
    response_model=CapteurTechResponse,
    summary="Marquer un capteur comme calibré (maintenant)",
    tags=["Technicien AquaSilure"],
)
async def tech_calibrate(
    id_capteur: int, user: CurrentUser, db: DbSession
) -> CapteurTechResponse:
    return await TechService(db).calibrate_capteur(user, id_capteur)
