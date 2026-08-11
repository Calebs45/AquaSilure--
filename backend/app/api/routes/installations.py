"""Technician installation workflow routes."""

from typing import List, Optional

from fastapi import APIRouter, Query

from app.dependencies.deps import CurrentUser, DbSession
from app.schemas.installation import (
    InstallationCompleteRequest,
    InstallationResponse,
    InstallationStartRequest,
)
from app.services.installation_service import InstallationService

router = APIRouter()


@router.get("", response_model=List[InstallationResponse], summary="Lister les installations techniques")
async def list_installations(
    user: CurrentUser,
    db: DbSession,
    statut: Optional[str] = Query(None),
) -> List[InstallationResponse]:
    return list(await InstallationService(db).list_installations(user, statut))


@router.get("/{id_installation}", response_model=InstallationResponse, summary="Détail d'une installation")
async def get_installation(id_installation: int, user: CurrentUser, db: DbSession) -> InstallationResponse:
    return await InstallationService(db).get_installation(user, id_installation)


@router.post("/{id_installation}/start", response_model=InstallationResponse, summary="Démarrer une installation")
async def start_installation(
    id_installation: int,
    payload: InstallationStartRequest,
    user: CurrentUser,
    db: DbSession,
) -> InstallationResponse:
    return await InstallationService(db).start(user, id_installation, payload)


@router.post("/{id_installation}/complete", response_model=InstallationResponse, summary="Valider une installation après ACK et tests")
async def complete_installation(
    id_installation: int,
    payload: InstallationCompleteRequest,
    user: CurrentUser,
    db: DbSession,
) -> InstallationResponse:
    return await InstallationService(db).complete(user, id_installation, payload)
