"""FastAPI dependency injection providers."""

from app.dependencies.deps import (
    CurrentStation,
    CurrentUser,
    DbSession,
    client_ip,
    ensure_exploitation_access,
    get_bassin_or_404,
    get_current_station,
    get_current_user,
    get_current_user_optional,
    get_db,
    get_user_membership,
    require_roles,
)

__all__ = [
    "CurrentStation",
    "CurrentUser",
    "DbSession",
    "client_ip",
    "ensure_exploitation_access",
    "get_bassin_or_404",
    "get_current_station",
    "get_current_user",
    "get_current_user_optional",
    "get_db",
    "get_user_membership",
    "require_roles",
]
