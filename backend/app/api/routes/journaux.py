"""Logs techniques — réservés technicien (redirige vers /tech)."""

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
async def logs_moved(user: CurrentUser, db: DbSession) -> None:
    _ = (user, db)
    raise ForbiddenError(
        "Journaux techniques : GET /api/v1/tech/stations/{id}/logs "
        "(rôle TECHNICIEN_AQUASILURE)."
    )
