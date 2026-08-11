"""User profile routes — no membership administration here."""

from typing import List

from fastapi import APIRouter, Query

from app.dependencies.deps import CurrentUser, DbSession
from app.schemas.auth import (
    PasswordChangeRequest,
    UserPublicResponse,
    UserResponse,
    UserUpdateRequest,
)
from app.schemas.common import MessageResponse
from app.services.user_service import UserService

router = APIRouter()


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Profil de l'utilisateur connecté",
)
async def get_me(user: CurrentUser) -> UserResponse:
    return UserResponse.model_validate(user)


@router.patch(
    "/me",
    response_model=UserResponse,
    summary="Mettre à jour mon profil",
)
async def patch_me(
    payload: UserUpdateRequest, user: CurrentUser, db: DbSession
) -> UserResponse:
    updated = await UserService(db).update_profile(user, payload)
    return UserResponse.model_validate(updated)


@router.patch(
    "/me/password",
    response_model=MessageResponse,
    summary="Changer mon mot de passe",
)
async def patch_me_password(
    payload: PasswordChangeRequest, user: CurrentUser, db: DbSession
) -> MessageResponse:
    await UserService(db).change_password(user, payload)
    return MessageResponse(message="Mot de passe mis à jour")


@router.get(
    "/search",
    response_model=List[UserPublicResponse],
    summary="Rechercher un utilisateur (invitation membre)",
)
async def search_users(
    user: CurrentUser,
    db: DbSession,
    q: str = Query(..., min_length=2, max_length=100, description="Email, nom ou prénom"),
    limit: int = Query(20, ge=1, le=50),
) -> List[UserPublicResponse]:
    _ = user  # authenticated only
    return await UserService(db).search(q=q, limit=limit)


@router.get(
    "/{id_utilisateur}",
    response_model=UserPublicResponse,
    summary="Profil public d'un utilisateur",
)
async def get_user_public(
    id_utilisateur: int, user: CurrentUser, db: DbSession
) -> UserPublicResponse:
    _ = user
    entity = await UserService(db).get(id_utilisateur)
    return UserPublicResponse(
        id_utilisateur=entity.id_utilisateur,
        prenom=entity.prenom,
        nom=entity.nom,
        email=entity.email,
    )
