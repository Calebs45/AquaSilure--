"""Dashboard aggregate endpoints for the web frontend."""

from typing import Optional

from fastapi import APIRouter, Query

from app.dependencies.deps import CurrentUser, DbSession
from app.schemas.dashboard import DashboardOverview, HistoriqueMesuresResponse
from app.services.dashboard_service import DashboardService

router = APIRouter()


@router.get(
    "/overview",
    response_model=DashboardOverview,
    summary="Vue d'ensemble (compteurs, IBT, alertes, stations, mesures)",
)
async def dashboard_overview(
    user: CurrentUser,
    db: DbSession,
    id_exploitation: Optional[int] = Query(
        default=None, description="Filtrer sur une exploitation"
    ),
    alertes_limit: int = Query(10, ge=1, le=50),
    ibt_history_limit: int = Query(30, ge=1, le=200),
) -> DashboardOverview:
    return await DashboardService(db).overview(
        user,
        id_exploitation=id_exploitation,
        alertes_limit=alertes_limit,
        ibt_history_limit=ibt_history_limit,
    )


@router.get(
    "/historique-mesures",
    response_model=HistoriqueMesuresResponse,
    summary="Série temporelle de mesures pour graphiques",
)
async def historique_mesures(
    user: CurrentUser,
    db: DbSession,
    id_bassin: int = Query(...),
    type_capteur: Optional[str] = Query(
        default=None,
        description="TEMPERATURE | PH | TURBIDITE | OXYGENE_DISSOUS | NIVEAU_EAU | NIVEAU_ALIMENT",
    ),
    hours: int = Query(24, ge=1, le=24 * 30),
    limit: int = Query(500, ge=1, le=5000),
) -> HistoriqueMesuresResponse:
    return await DashboardService(db).historique_mesures(
        user,
        id_bassin=id_bassin,
        type_capteur=type_capteur,
        hours=hours,
        limit=limit,
    )
