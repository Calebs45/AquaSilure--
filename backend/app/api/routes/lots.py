"""Lot acquisition read routes (JWT user)."""

from typing import List

from fastapi import APIRouter, Query

from app.dependencies.deps import CurrentUser, DbSession
from app.schemas.iot import LotResponse
from app.services.mesure_service import MesureService

router = APIRouter()


@router.get(
    "",
    response_model=List[LotResponse],
    summary="Lister les lots d'une station",
)
async def list_lots(
    user: CurrentUser,
    db: DbSession,
    id_station: int = Query(...),
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
) -> List[LotResponse]:
    items = await MesureService(db).list_lots_by_station(
        user, id_station, offset=offset, limit=limit
    )
    return [LotResponse.model_validate(x) for x in items]


@router.get(
    "/{id_lot}",
    response_model=LotResponse,
    summary="Détail d'un lot + mesures",
)
async def get_lot(id_lot: int, user: CurrentUser, db: DbSession) -> LotResponse:
    lot = await MesureService(db).get_lot(user, id_lot)
    return LotResponse.model_validate(lot)
