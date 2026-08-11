"""Authentication routes."""

from typing import Optional

from fastapi import APIRouter, Request, Security, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.dependencies.deps import CurrentUser, DbSession
from app.schemas.auth import (
    LoginRequest,
    LogoutRequest,
    PasswordChangeRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
    UserUpdateRequest,
)
from app.schemas.common import MessageResponse
from app.services.auth_service import AuthService
from app.utils.logging import get_logger

router = APIRouter()
security_log = get_logger("security")
bearer_optional = HTTPBearer(auto_error=False)


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Créer un compte utilisateur",
)
async def register(payload: RegisterRequest, db: DbSession) -> UserResponse:
    user = await AuthService(db).register(payload)
    security_log.info("user_registered email=%s id=%s", user.email, user.id_utilisateur)
    return UserResponse.model_validate(user)


@router.post("/login", response_model=TokenResponse, summary="Connexion email / mot de passe")
async def login(payload: LoginRequest, request: Request, db: DbSession) -> TokenResponse:
    tokens = await AuthService(db).login(payload)
    security_log.info(
        "user_login email=%s ip=%s",
        payload.email,
        request.client.host if request.client else "unknown",
    )
    return tokens


@router.post("/refresh", response_model=TokenResponse, summary="Rafraîchir les jetons (rotation)")
async def refresh(payload: RefreshRequest, db: DbSession) -> TokenResponse:
    return await AuthService(db).refresh(payload.refresh_token)


@router.post(
    "/logout",
    response_model=MessageResponse,
    summary="Déconnexion — révoque access (+ refresh si fourni)",
)
async def logout(
    db: DbSession,
    user: CurrentUser,
    payload: Optional[LogoutRequest] = None,
    credentials: Optional[HTTPAuthorizationCredentials] = Security(bearer_optional),
) -> MessageResponse:
    access = credentials.credentials if credentials else None
    refresh_tok = payload.refresh_token if payload else None
    await AuthService(db).logout(
        access_token=access,
        refresh_token=refresh_tok,
        user_id=user.id_utilisateur,
    )
    security_log.info("user_logout id=%s", user.id_utilisateur)
    return MessageResponse(message="Déconnecté — jetons révoqués")


@router.get("/me", response_model=UserResponse, summary="Profil de l'utilisateur connecté")
async def me(user: CurrentUser) -> UserResponse:
    return UserResponse.model_validate(user)


@router.patch("/me", response_model=UserResponse, summary="Mettre à jour le profil")
async def update_me(
    payload: UserUpdateRequest, user: CurrentUser, db: DbSession
) -> UserResponse:
    updated = await AuthService(db).update_profile(user, payload)
    return UserResponse.model_validate(updated)


@router.post(
    "/me/password",
    response_model=MessageResponse,
    summary="Changer le mot de passe",
)
async def change_password(
    payload: PasswordChangeRequest, user: CurrentUser, db: DbSession
) -> MessageResponse:
    await AuthService(db).change_password(user, payload)
    security_log.info("password_changed id=%s", user.id_utilisateur)
    return MessageResponse(message="Mot de passe mis à jour")
