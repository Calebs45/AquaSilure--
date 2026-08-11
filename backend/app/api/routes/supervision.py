"""Routes de supervision F7/F8/F9."""

from typing import List, Optional

from fastapi import APIRouter, Query

from app.dependencies.deps import CurrentUser, DbSession
from app.schemas.supervision import (
    BassinSupervisionDTO,
    CapteurSupervisionDTO,
    EvenementDTO,
    SeriePointDTO,
    StationSupervisionDTO,
)
from app.services.supervision_service import SupervisionService

router = APIRouter()


@router.get(
    "/bassins/{id_bassin}",
    response_model=BassinSupervisionDTO,
    summary="Centre de supervision temps réel d'un bassin (F7)",
    tags=["Supervision — Bassin"],
)
async def supervise_bassin(
    id_bassin: int, user: CurrentUser, db: DbSession
) -> BassinSupervisionDTO:
    return await SupervisionService(db).bassin_supervision(user, id_bassin)


@router.get(
    "/bassins/{id_bassin}/series",
    response_model=List[SeriePointDTO],
    summary="Séries temporelles d'un bassin",
    tags=["Supervision — Bassin"],
)
async def bassin_series(
    id_bassin: int,
    user: CurrentUser,
    db: DbSession,
    type_capteur: Optional[str] = Query(None),
    hours: int = Query(24, ge=1, le=24 * 90),
    limit: int = Query(500, ge=1, le=5000),
) -> List[SeriePointDTO]:
    return await SupervisionService(db).bassin_series(
        user, id_bassin, type_capteur=type_capteur, hours=hours, limit=limit
    )


@router.get(
    "/bassins/{id_bassin}/timeline",
    response_model=List[EvenementDTO],
    summary="Timeline unifiée du bassin",
    tags=["Supervision — Bassin"],
)
async def bassin_timeline(
    id_bassin: int,
    user: CurrentUser,
    db: DbSession,
    limit: int = Query(50, ge=1, le=200),
) -> List[EvenementDTO]:
    return await SupervisionService(db).bassin_timeline(user, id_bassin, limit=limit)


@router.get(
    "/stations/{id_station}",
    response_model=StationSupervisionDTO,
    summary="Supervision technique d'une station IoT (F8)",
    tags=["Supervision — Station"],
)
async def supervise_station(
    id_station: int, user: CurrentUser, db: DbSession
) -> StationSupervisionDTO:
    return await SupervisionService(db).station_supervision(user, id_station)


@router.get(
    "/capteurs/{id_capteur}",
    response_model=CapteurSupervisionDTO,
    summary="Supervision / métrologie d'un capteur (F9)",
    tags=["Supervision — Capteur"],
)
async def supervise_capteur(
    id_capteur: int,
    user: CurrentUser,
    db: DbSession,
    hours: int = Query(24, ge=1, le=24 * 90),
) -> CapteurSupervisionDTO:
    return await SupervisionService(db).capteur_supervision(
        user, id_capteur, hours=hours
    )
