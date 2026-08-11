"""Mesure read routes."""

from typing import List

from fastapi import APIRouter, Query

from app.dependencies.deps import CurrentUser, DbSession
from app.schemas.iot import MesureResponse
from app.services.mesure_service import MesureService

router = APIRouter()


@router.get(
    "",
    response_model=List[MesureResponse],
    summary="Lister les mesures d'un capteur",
)
async def list_mesures(
    user: CurrentUser,
    db: DbSession,
    id_capteur: int = Query(...),
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
) -> List[MesureResponse]:
    items = await MesureService(db).list_mesures_by_capteur(
        user, id_capteur, offset=offset, limit=limit
    )
    return [MesureResponse.model_validate(m) for m in items]


@router.get(
    "/{id_mesure}",
    response_model=MesureResponse,
    summary="Détail d'une mesure",
)
async def get_mesure(
    id_mesure: int, user: CurrentUser, db: DbSession
) -> MesureResponse:
    m = await MesureService(db).get_mesure(user, id_mesure)
    return MesureResponse.model_validate(m)
