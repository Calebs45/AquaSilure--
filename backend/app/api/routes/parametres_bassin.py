"""Paramètres fonctionnels du bassin (remplace le CRUD seuils technique)."""

from fastapi import APIRouter

from app.core.exceptions import ForbiddenError
from app.dependencies.deps import CurrentUser, DbSession
from app.schemas.metier import ParametresBassinResponse, ParametresBassinUpdate
from app.services.parametres_bassin_service import ParametresBassinService

router = APIRouter()


@router.get(
    "/{id_bassin}/parametres",
    response_model=ParametresBassinResponse,
    summary="Objectifs qualité d'eau du bassin",
    tags=["Métier — Bassins"],
)
async def get_parametres(
    id_bassin: int, user: CurrentUser, db: DbSession
) -> ParametresBassinResponse:
    return await ParametresBassinService(db).get(user, id_bassin)


@router.put(
    "/{id_bassin}/parametres",
    deprecated=True,
    summary="Bloqué : les seuils proviennent de la configuration bassin",
    tags=["Deprecated"],
)
async def put_parametres_deprecated(
    id_bassin: int,
    payload: ParametresBassinUpdate,
    user: CurrentUser,
    db: DbSession,
) -> None:
    _ = (id_bassin, payload, user, db)
    raise ForbiddenError(
        "Les seuils opérationnels sont en lecture seule. Créez une nouvelle version dans "
        "Configuration bassin, puis validez et activez-la."
    )
