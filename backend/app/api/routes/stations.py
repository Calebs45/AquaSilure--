"""Stations — vue métier client (pas de config matérielle)."""

from typing import List

from fastapi import APIRouter, Query

from app.dependencies.deps import CurrentUser, DbSession
from app.schemas.metier import StationMetierResponse, StationMetierUpdate
from app.services.metier_station_service import MetierStationService

router = APIRouter()


@router.get(
    "",
    response_model=List[StationMetierResponse],
    summary="Stations d'un bassin (vue métier)",
    tags=["Métier — Stations"],
)
async def list_stations_metier(
    user: CurrentUser,
    db: DbSession,
    id_bassin: int = Query(...),
) -> List[StationMetierResponse]:
    return await MetierStationService(db).list_by_bassin(user, id_bassin)


@router.get(
    "/{id_station}",
    response_model=StationMetierResponse,
    summary="Détail station (état, capteurs, dernières valeurs)",
    tags=["Métier — Stations"],
)
async def get_station_metier(
    id_station: int, user: CurrentUser, db: DbSession
) -> StationMetierResponse:
    return await MetierStationService(db).get(user, id_station)


@router.patch(
    "/{id_station}",
    response_model=StationMetierResponse,
    summary="Renommer une station (affichage uniquement)",
    tags=["Métier — Stations"],
)
async def rename_station(
    id_station: int,
    payload: StationMetierUpdate,
    user: CurrentUser,
    db: DbSession,
) -> StationMetierResponse:
    return await MetierStationService(db).rename(user, id_station, payload)
