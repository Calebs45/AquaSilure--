"""Bassin routes."""

from typing import List

from fastapi import APIRouter, Query, status

from app.dependencies.deps import CurrentUser, DbSession
from app.schemas.bassin import BassinCreate, BassinResponse, BassinUpdate
from app.services.bassin_service import BassinService

router = APIRouter()


@router.post(
    "",
    response_model=BassinResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Créer un bassin",
)
async def create_bassin(
    payload: BassinCreate, user: CurrentUser, db: DbSession
) -> BassinResponse:
    bassin = await BassinService(db).create(user, payload)
    return BassinResponse.model_validate(bassin)


@router.get(
    "",
    response_model=List[BassinResponse],
    summary="Lister les bassins d'une exploitation",
)
async def list_bassins(
    user: CurrentUser,
    db: DbSession,
    id_exploitation: int = Query(..., description="ID exploitation"),
) -> List[BassinResponse]:
    items = await BassinService(db).list_by_exploitation(user, id_exploitation)
    return [BassinResponse.model_validate(b) for b in items]


@router.get(
    "/{id_bassin}",
    response_model=BassinResponse,
    summary="Détail d'un bassin",
)
async def get_bassin(
    id_bassin: int, user: CurrentUser, db: DbSession
) -> BassinResponse:
    bassin = await BassinService(db).get(user, id_bassin)
    return BassinResponse.model_validate(bassin)


@router.patch(
    "/{id_bassin}",
    response_model=BassinResponse,
    summary="Modifier un bassin",
)
async def update_bassin(
    id_bassin: int,
    payload: BassinUpdate,
    user: CurrentUser,
    db: DbSession,
) -> BassinResponse:
    bassin = await BassinService(db).update(user, id_bassin, payload)
    return BassinResponse.model_validate(bassin)
