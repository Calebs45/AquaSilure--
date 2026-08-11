"""
AquaSilure API — FastAPI application entrypoint.

Station intelligente de surveillance et d'assistance
à l'élevage du Silure africain (Clarias gariepinus).

Architecture: Clean Architecture / DDD lite
  api → services → repositories → models (SQLAlchemy) → MySQL

Surfaces:
  - Métier (client)     /api/v1/*
  - Technicien          /api/v1/tech/*
  - IoT ESP32           /api/v1/iot/*
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.api.router import api_router
from app.config.settings import settings
from app.db.database import close_db
from app.middlewares.error_handlers import register_exception_handlers
from app.middlewares.rate_limit import RateLimitMiddleware
from app.middlewares.request_logging import RequestLoggingMiddleware
from app.middlewares.security_headers import SecurityHeadersMiddleware
from app.utils.logging import get_logger, setup_logging

setup_logging("logs")
logger = get_logger("main")


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    if settings.is_production and settings.secret_key.startswith("dev-"):
        logger.warning(
            "SECRET_KEY semble être une valeur de développement en environnement production"
        )
    logger.info(
        "startup service=%s env=%s version=%s rate_limit=%s",
        settings.app_name,
        settings.app_env,
        __version__,
        settings.rate_limit_enabled,
    )
    yield
    logger.info("shutdown")
    await close_db()


_docs = "/docs" if settings.docs_enabled else None
_redoc = "/redoc" if settings.docs_enabled else None
_openapi = "/openapi.json" if settings.docs_enabled else None

app = FastAPI(
    title=settings.app_name,
    version=__version__,
    description=(
       
        "## Surfaces\n"
        "- **Métier (client)** : exploitations, bassins, mesures, alertes, appairage\n"
        "- **Technicien** : `/api/v1/tech/*` (rôle `TECHNICIEN_AQUASILURE`)\n"
        "- **IoT ESP32** : `/api/v1/iot/*` (headers `X-Station-Id` + `X-Station-Api-Key`)\n\n"
        "## Authentification\n"
        "- **Utilisateurs** : `Authorization: Bearer <JWT>` via `POST /api/v1/auth/login`\n"
        "- **Logout** : révoque le jeton (denylist MVP)\n"
        "- **Stations** : clé API hashée SHA-256\n\n"
        "## Rôles exploitation\n"
        "`PROPRIETAIRE` · `GESTIONNAIRE` · `OBSERVATEUR`\n"
    ),
    docs_url=_docs,
    redoc_url=_redoc,
    openapi_url=_openapi,
    lifespan=lifespan,
)

# Middleware order: last added = outermost on request
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)

app.include_router(api_router, prefix=settings.api_v1_prefix)


@app.get("/", tags=["Root"], summary="Métadonnées du service")
async def root() -> dict:
    return {
        "service": settings.app_name,
        "version": __version__,
        "docs": "/docs" if settings.docs_enabled else None,
        "redoc": "/redoc" if settings.docs_enabled else None,
        "api": settings.api_v1_prefix,
        "health": f"{settings.api_v1_prefix}/health",
        "surfaces": {
            "metier": settings.api_v1_prefix,
            "technicien": f"{settings.api_v1_prefix}/tech",
            "iot": f"{settings.api_v1_prefix}/iot",
        },
    }
