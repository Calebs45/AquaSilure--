"""Nourrissage routes."""

from typing import List

from fastapi import APIRouter, Query, status

from app.dependencies.deps import CurrentUser, DbSession
from app.schemas.nourrissage import (
    NourrissageCreate,
    NourrissageResponse,
    NourrissageUpdate,
)
from app.services.nourrissage_service import NourrissageService

router = APIRouter()


@router.post(
    "",
    response_model=NourrissageResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Enregistrer un nourrissage",
)
async def create_nourrissage(
    payload: NourrissageCreate, user: CurrentUser, db: DbSession
) -> NourrissageResponse:
    entity = await NourrissageService(db).create(user, payload)
    return NourrissageResponse.model_validate(entity)


@router.get(
    "",
    response_model=List[NourrissageResponse],
    summary="Lister les nourrissages d'un bassin",
)
async def list_nourrissages(
    user: CurrentUser,
    db: DbSession,
    id_bassin: int = Query(...),
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
) -> List[NourrissageResponse]:
    items = await NourrissageService(db).list_by_bassin(
        user, id_bassin, offset=offset, limit=limit
    )
    return [NourrissageResponse.model_validate(n) for n in items]


@router.get(
    "/{id_nourrissage}",
    response_model=NourrissageResponse,
    summary="Détail d'un nourrissage",
)
async def get_nourrissage(
    id_nourrissage: int, user: CurrentUser, db: DbSession
) -> NourrissageResponse:
    entity = await NourrissageService(db).get(user, id_nourrissage)
    return NourrissageResponse.model_validate(entity)


@router.patch(
    "/{id_nourrissage}",
    response_model=NourrissageResponse,
    summary="Mettre à jour un nourrissage",
)
async def update_nourrissage(
    id_nourrissage: int,
    payload: NourrissageUpdate,
    user: CurrentUser,
    db: DbSession,
) -> NourrissageResponse:
    entity = await NourrissageService(db).update(user, id_nourrissage, payload)
    return NourrissageResponse.model_validate(entity)
