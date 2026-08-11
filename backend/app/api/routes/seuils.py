"""
Seuils techniques — déprécié côté client.

Utiliser PUT /bassins/{id}/parametres (objectifs fonctionnels).
"""

from fastapi import APIRouter

from app.core.exceptions import ForbiddenError
from app.dependencies.deps import CurrentUser, DbSession

router = APIRouter()


@router.api_route(
    "",
    methods=["GET", "POST"],
    include_in_schema=False,
    deprecated=True,
)
async def seuils_moved(user: CurrentUser, db: DbSession) -> None:
    _ = (user, db)
    raise ForbiddenError(
        "Utilisez GET/PUT /api/v1/bassins/{id_bassin}/parametres "
        "pour les objectifs qualité d'eau (min/max fonctionnels)."
    )


@router.api_route(
    "/{id_seuil}",
    methods=["GET", "PATCH", "DELETE"],
    include_in_schema=False,
    deprecated=True,
)
async def seuil_id_moved(id_seuil: int, user: CurrentUser, db: DbSession) -> None:
    _ = (id_seuil, user, db)
    raise ForbiddenError(
        "Utilisez GET/PUT /api/v1/bassins/{id_bassin}/parametres."
    )
