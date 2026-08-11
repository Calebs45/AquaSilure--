"""
Exploitation members administration.

All rights come from MembreExploitation.role (PROPRIETAIRE only for writes).
"""

from typing import List, Optional

from fastapi import APIRouter, Query, Request, status

from app.dependencies.deps import CurrentUser, DbSession, client_ip
from app.schemas.common import MessageResponse
from app.schemas.exploitation import MembreCreate, MembreResponse, MembreRoleUpdate
from app.services.member_service import MemberService

router = APIRouter()


@router.get(
    "",
    response_model=List[MembreResponse],
    summary="Lister les membres de l'exploitation",
)
async def list_members(
    id_exploitation: int,
    user: CurrentUser,
    db: DbSession,
    actifs_only: bool = Query(False, description="Filtrer les adhésions actives"),
) -> List[MembreResponse]:
    return await MemberService(db).list_members(
        user, id_exploitation, actifs_only=actifs_only
    )


@router.post(
    "",
    response_model=MembreResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Inviter un membre (par email)",
)
async def invite_member(
    id_exploitation: int,
    payload: MembreCreate,
    request: Request,
    user: CurrentUser,
    db: DbSession,
) -> MembreResponse:
    return await MemberService(db).invite_member(
        user,
        id_exploitation,
        payload,
        ip_adresse=client_ip(request),
    )


@router.get(
    "/{id_utilisateur}",
    response_model=MembreResponse,
    summary="Détail d'un membre",
)
async def get_member(
    id_exploitation: int,
    id_utilisateur: int,
    user: CurrentUser,
    db: DbSession,
) -> MembreResponse:
    return await MemberService(db).get_member(user, id_exploitation, id_utilisateur)


@router.patch(
    "/{id_utilisateur}/change-role",
    response_model=MembreResponse,
    summary="Changer le rôle d'un membre (PROPRIETAIRE)",
)
async def change_role(
    id_exploitation: int,
    id_utilisateur: int,
    payload: MembreRoleUpdate,
    request: Request,
    user: CurrentUser,
    db: DbSession,
) -> MembreResponse:
    return await MemberService(db).change_role(
        user,
        id_exploitation,
        id_utilisateur,
        payload,
        ip_adresse=client_ip(request),
    )


@router.patch(
    "/{id_utilisateur}/activate",
    response_model=MembreResponse,
    summary="Activer l'adhésion d'un membre (PROPRIETAIRE)",
)
async def activate_member(
    id_exploitation: int,
    id_utilisateur: int,
    request: Request,
    user: CurrentUser,
    db: DbSession,
) -> MembreResponse:
    return await MemberService(db).activate_member(
        user,
        id_exploitation,
        id_utilisateur,
        ip_adresse=client_ip(request),
    )


@router.patch(
    "/{id_utilisateur}/deactivate",
    response_model=MembreResponse,
    summary="Désactiver l'adhésion d'un membre (PROPRIETAIRE)",
)
async def deactivate_member(
    id_exploitation: int,
    id_utilisateur: int,
    request: Request,
    user: CurrentUser,
    db: DbSession,
) -> MembreResponse:
    return await MemberService(db).deactivate_member(
        user,
        id_exploitation,
        id_utilisateur,
        ip_adresse=client_ip(request),
    )


@router.delete(
    "/{id_utilisateur}",
    response_model=MessageResponse,
    summary="Retirer un membre de l'exploitation (PROPRIETAIRE)",
)
async def remove_member(
    id_exploitation: int,
    id_utilisateur: int,
    request: Request,
    user: CurrentUser,
    db: DbSession,
) -> MessageResponse:
    await MemberService(db).remove_member(
        user,
        id_exploitation,
        id_utilisateur,
        ip_adresse=client_ip(request),
    )
    return MessageResponse(message="Membre retiré de l'exploitation")
