"""Health and readiness endpoints."""

from fastapi import APIRouter
from sqlalchemy import text

from app.config.settings import settings
from app.dependencies.deps import DbSession

router = APIRouter()


@router.get("/health", summary="Liveness probe")
async def health() -> dict:
    return {
        "status": "ok",
        "service": settings.app_name,
        "env": settings.app_env,
        "version": "1.0.0",
    }


@router.get("/ready", summary="Readiness probe (DB)")
async def ready(db: DbSession) -> dict:
    await db.execute(text("SELECT 1"))
    return {"status": "ready", "database": "ok"}
