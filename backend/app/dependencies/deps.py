"""FastAPI dependencies: auth (JWT user + station API key), DB, membership."""

from __future__ import annotations

from typing import Annotated, Optional, Sequence

from fastapi import Depends, Header, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import ForbiddenError, NotFoundError, UnauthorizedError
from app.db.database import get_db
from app.models.enums import RoleMembre, StatutStation
from app.models.membre_exploitation import MembreExploitation
from app.models.station import Station
from app.models.utilisateur import Utilisateur
from app.security.security import safe_decode_token, verify_api_key
from app.security.token_store import token_denylist
from app.services.authorization_service import AuthorizationService

bearer_scheme = HTTPBearer(auto_error=False)

DbSession = Annotated[AsyncSession, Depends(get_db)]


async def get_current_user(
    db: DbSession,
    credentials: Annotated[
        Optional[HTTPAuthorizationCredentials],
        Security(bearer_scheme),
    ] = None,
) -> Utilisateur:
    """Resolve the current user from a Bearer JWT access token."""
    if credentials is None or not credentials.credentials:
        raise UnauthorizedError("Jeton d'accès manquant")

    payload = safe_decode_token(credentials.credentials)
    if payload is None or payload.get("type") != "access":
        raise UnauthorizedError("Jeton d'accès invalide ou expiré")

    jti = payload.get("jti")
    if token_denylist.is_revoked(jti):
        raise UnauthorizedError("Jeton révoqué — reconnectez-vous")

    sub = payload.get("sub")
    if sub is None:
        raise UnauthorizedError("Jeton d'accès invalide")

    try:
        user_id = int(sub)
    except (TypeError, ValueError) as exc:
        raise UnauthorizedError("Jeton d'accès invalide") from exc

    result = await db.execute(
        select(Utilisateur).where(Utilisateur.id_utilisateur == user_id)
    )
    user = result.scalar_one_or_none()
    if user is None:
        raise UnauthorizedError("Utilisateur introuvable")
    if not user.est_actif:
        raise ForbiddenError("Compte utilisateur désactivé")
    return user


async def get_current_user_optional(
    db: DbSession,
    credentials: Annotated[
        Optional[HTTPAuthorizationCredentials],
        Security(bearer_scheme),
    ] = None,
) -> Optional[Utilisateur]:
    if credentials is None or not credentials.credentials:
        return None
    return await get_current_user(db=db, credentials=credentials)


CurrentUser = Annotated[Utilisateur, Depends(get_current_user)]


async def get_current_station(
    db: DbSession,
    x_station_api_key: Annotated[Optional[str], Header(alias="X-Station-Api-Key")] = None,
    x_station_id: Annotated[Optional[str], Header(alias="X-Station-Id")] = None,
) -> Station:
    """
    Authenticate an IoT station via headers:
      X-Station-Id: identifiant_station
      X-Station-Api-Key: plain API key
    """
    if not x_station_api_key or not x_station_id:
        raise UnauthorizedError(
            "Authentification station requise "
            "(headers X-Station-Id et X-Station-Api-Key)"
        )

    result = await db.execute(
        select(Station)
        .options(selectinload(Station.capteurs), selectinload(Station.bassin))
        .where(Station.identifiant_station == x_station_id)
    )
    station = result.scalar_one_or_none()
    if station is None:
        raise UnauthorizedError("Station inconnue")

    if station.statut == StatutStation.DESACTIVEE:
        raise ForbiddenError("Station désactivée")

    if not verify_api_key(x_station_api_key, station.cle_api_hash):
        raise UnauthorizedError("Clé API station invalide")

    return station


CurrentStation = Annotated[Station, Depends(get_current_station)]


def require_roles(*allowed: RoleMembre):
    """
    Dependency factory: ensure the current user has one of the allowed roles
    on the exploitation identified by path param `id_exploitation`.
    Membership must be active.
    """

    async def _checker(
        id_exploitation: int,
        user: CurrentUser,
        db: DbSession,
    ) -> MembreExploitation:
        authz = AuthorizationService(db)
        return await authz.require_roles(user, id_exploitation, allowed)

    return _checker


async def get_user_membership(
    db: AsyncSession,
    id_exploitation: int,
    id_utilisateur: int,
    *,
    require_active: bool = True,
) -> Optional[MembreExploitation]:
    authz = AuthorizationService(db)
    return await authz.get_membership(
        id_exploitation, id_utilisateur, require_active=require_active
    )


async def ensure_exploitation_access(
    db: AsyncSession,
    id_exploitation: int,
    user: Utilisateur,
    allowed_roles: Optional[Sequence[RoleMembre]] = None,
) -> MembreExploitation:
    """
    Backward-compatible helper used by existing services.
    Prefer AuthorizationService directly in new code.
    """
    authz = AuthorizationService(db)
    if allowed_roles:
        return await authz.require_roles(user, id_exploitation, allowed_roles)
    return await authz.can_read(user, id_exploitation)


async def get_bassin_or_404(db: AsyncSession, id_bassin: int):
    from app.models.bassin import Bassin

    result = await db.execute(select(Bassin).where(Bassin.id_bassin == id_bassin))
    bassin = result.scalar_one_or_none()
    if bassin is None:
        raise NotFoundError("Bassin introuvable")
    return bassin


def client_ip(request) -> Optional[str]:
    """Extract client IP from request (best-effort)."""
    if request is None:
        return None
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client:
        return request.client.host
    return None
