"""
Capteurs — lecture métier uniquement.

Création / GPIO / calibration → API IoT discovery ou /tech/*
"""

from typing import List

from fastapi import APIRouter, Query

from app.core.exceptions import ForbiddenError
from app.dependencies.deps import CurrentUser, DbSession
from app.schemas.metier import CapteurMetierResponse
from app.services.metier_station_service import MetierStationService

router = APIRouter()


@router.get(
    "",
    response_model=List[CapteurMetierResponse],
    summary="Capteurs d'une station (libellés métier, dernières valeurs)",
    tags=["Métier — Stations"],
)
async def list_capteurs_metier(
    user: CurrentUser,
    db: DbSession,
    id_station: int = Query(...),
) -> List[CapteurMetierResponse]:
    station = await MetierStationService(db).get(user, id_station)
    return station.capteurs


@router.post(
    "",
    include_in_schema=False,
    deprecated=True,
)
async def create_capteur_forbidden() -> None:
    raise ForbiddenError(
        "Les capteurs sont créés automatiquement à l'enregistrement IoT "
        "(/iot/register, /iot/discovery) ou par un technicien AquaSilure."
    )


@router.patch(
    "/{id_capteur}",
    include_in_schema=False,
    deprecated=True,
)
async def patch_capteur_forbidden() -> None:
    raise ForbiddenError(
        "Configuration capteur réservée à GET/PATCH /api/v1/tech/capteurs/{id}."
    )
