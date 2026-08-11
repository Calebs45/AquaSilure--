"""Authentication and user account service."""

from __future__ import annotations

from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.config.settings import settings
from app.core.exceptions import ConflictError, UnauthorizedError, ValidationAppError
from app.models.enums import RolePlateforme
from app.models.utilisateur import Utilisateur
from app.repositories.utilisateur_repo import UtilisateurRepository
from app.schemas.auth import (
    LoginRequest,
    PasswordChangeRequest,
    RegisterRequest,
    TokenResponse,
    UserUpdateRequest,
)
from app.security.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    safe_decode_token,
    token_expiry_unix,
    verify_password,
)
from app.security.token_store import token_denylist
from app.utils.logging import get_logger

logger = get_logger("auth")


class AuthService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.users = UtilisateurRepository(session)

    async def register(self, data: RegisterRequest) -> Utilisateur:
        email = data.email.lower().strip()
        existing = await self.users.get_by_email(email)
        if existing is not None:
            raise ConflictError("Un compte existe déjà avec cet email")

        user = Utilisateur(
            prenom=data.prenom.strip(),
            nom=data.nom.strip(),
            email=email,
            mot_de_passe_hash=hash_password(data.mot_de_passe),
            est_actif=True,
            role_plateforme=RolePlateforme.CLIENT,
        )
        return await self.users.add(user)

    async def login(self, data: LoginRequest) -> TokenResponse:
        user = await self.users.get_by_email(data.email.lower().strip())
        if user is None or not verify_password(data.mot_de_passe, user.mot_de_passe_hash):
            raise UnauthorizedError("Email ou mot de passe incorrect")
        if not user.est_actif:
            raise UnauthorizedError("Compte désactivé")
        return self._tokens_for(user)

    def _tokens_for(self, user: Utilisateur) -> TokenResponse:
        role = getattr(user, "role_plateforme", None)
        role_val = role.value if role is not None and hasattr(role, "value") else "CLIENT"
        access = create_access_token(
            user.id_utilisateur,
            extra_claims={"email": user.email, "role_plateforme": role_val},
        )
        refresh = create_refresh_token(user.id_utilisateur)
        return TokenResponse(
            access_token=access,
            refresh_token=refresh,
            expires_in=settings.access_token_expire_minutes * 60,
            role_plateforme=role if role is not None else RolePlateforme.CLIENT,
        )

    async def refresh(self, refresh_token: str) -> TokenResponse:
        payload = safe_decode_token(refresh_token)
        if payload is None or payload.get("type") != "refresh":
            raise UnauthorizedError("Refresh token invalide ou expiré")

        jti = payload.get("jti")
        if token_denylist.is_revoked(jti):
            raise UnauthorizedError("Refresh token révoqué — reconnectez-vous")

        try:
            user_id = int(payload["sub"])
        except (KeyError, TypeError, ValueError) as exc:
            raise UnauthorizedError("Refresh token invalide") from exc

        user = await self.users.get(user_id)
        if user is None or not user.est_actif:
            raise UnauthorizedError("Utilisateur invalide")

        # Rotate refresh: revoke the presented one
        if jti:
            token_denylist.revoke(jti, token_expiry_unix(payload))
            logger.info("refresh_rotated user_id=%s", user_id)

        return self._tokens_for(user)

    async def logout(
        self,
        *,
        access_token: Optional[str] = None,
        refresh_token: Optional[str] = None,
        user_id: Optional[int] = None,
    ) -> None:
        """Revoke presented tokens (access and/or refresh) via denylist."""
        revoked = 0
        for token, expected_type in (
            (access_token, "access"),
            (refresh_token, "refresh"),
        ):
            if not token:
                continue
            payload = safe_decode_token(token)
            if payload is None:
                continue
            if payload.get("type") != expected_type:
                continue
            jti = payload.get("jti")
            if jti:
                token_denylist.revoke(jti, token_expiry_unix(payload))
                revoked += 1
        logger.info("logout user_id=%s tokens_revoked=%s", user_id, revoked)

    async def update_profile(self, user: Utilisateur, data: UserUpdateRequest) -> Utilisateur:
        if data.prenom is not None:
            user.prenom = data.prenom.strip()
        if data.nom is not None:
            user.nom = data.nom.strip()
        await self.session.flush()
        await self.session.refresh(user)
        return user

    async def change_password(self, user: Utilisateur, data: PasswordChangeRequest) -> None:
        if not verify_password(data.mot_de_passe_actuel, user.mot_de_passe_hash):
            raise ValidationAppError("Mot de passe actuel incorrect")
        user.mot_de_passe_hash = hash_password(data.nouveau_mot_de_passe)
        await self.session.flush()
