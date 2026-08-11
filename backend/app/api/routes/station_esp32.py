"""Compat : anciennes routes /station/* → utiliser /iot/*."""

from fastapi import APIRouter

from app.core.exceptions import ForbiddenError

router = APIRouter()


@router.api_route(
    "/{path:path}",
    methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    include_in_schema=False,
    deprecated=True,
)
async def station_path_moved(path: str) -> None:
    _ = path
    raise ForbiddenError(
        "Endpoints déplacés sous /api/v1/iot/* "
        "(register, measurements, heartbeat, discovery, events, config)."
    )


@router.api_route(
    "",
    methods=["GET", "POST"],
    include_in_schema=False,
    deprecated=True,
)
async def station_root_moved() -> None:
    raise ForbiddenError("Utilisez /api/v1/iot/*")
