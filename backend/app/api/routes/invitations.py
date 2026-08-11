"""Codes d'activation station (appairage propriétaire → ESP32)."""

from typing import List

from fastapi import APIRouter, Query, Request, status

from app.dependencies.deps import CurrentUser, DbSession, client_ip
from app.schemas.metier import InvitationStationCreate, InvitationStationResponse
from app.services.pairing_service import PairingService

router = APIRouter()


@router.post(
    "",
    response_model=InvitationStationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Générer un code d'activation pour ajouter une station",
    tags=["Métier — Appairage"],
)
async def create_invitation(
    payload: InvitationStationCreate,
    request: Request,
    user: CurrentUser,
    db: DbSession,
) -> InvitationStationResponse:
    return await PairingService(db).create_invitation(
        user, payload, ip_adresse=client_ip(request)
    )


@router.get(
    "",
    response_model=List[InvitationStationResponse],
    summary="Lister les codes d'activation d'un bassin",
    tags=["Métier — Appairage"],
)
async def list_invitations(
    user: CurrentUser,
    db: DbSession,
    id_bassin: int = Query(...),
) -> List[InvitationStationResponse]:
    return await PairingService(db).list_invitations(user, id_bassin)


@router.delete(
    "/{id_invitation}",
    response_model=InvitationStationResponse,
    summary="Annuler un code d'activation",
    tags=["Métier — Appairage"],
)
async def cancel_invitation(
    id_invitation: int, user: CurrentUser, db: DbSession
) -> InvitationStationResponse:
    return await PairingService(db).cancel_invitation(user, id_invitation)
