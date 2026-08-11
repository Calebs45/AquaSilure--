"""Analyse bien-être routes."""

from typing import List

from fastapi import APIRouter, Query

from app.dependencies.deps import CurrentUser, DbSession
from app.schemas.analyse import AnalyseResponse, RecommandationResponse, RecommandationUpdate
from app.services.alerte_service import AlerteService

router = APIRouter()


@router.get(
    "",
    response_model=List[AnalyseResponse],
    summary="Lister les analyses d'un bassin",
)
async def list_analyses(
    user: CurrentUser,
    db: DbSession,
    id_bassin: int = Query(...),
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
) -> List[AnalyseResponse]:
    items = await AlerteService(db).list_analyses(user, id_bassin, offset=offset, limit=limit)
    return [AnalyseResponse.model_validate(a) for a in items]


@router.get(
    "/{id_analyse}",
    response_model=AnalyseResponse,
    summary="Détail d'une analyse + recommandations",
)
async def get_analyse(
    id_analyse: int, user: CurrentUser, db: DbSession
) -> AnalyseResponse:
    analyse = await AlerteService(db).get_analyse(user, id_analyse)
    return AnalyseResponse.model_validate(analyse)


@router.patch(
    "/recommandations/{id_recommandation}",
    response_model=RecommandationResponse,
    summary="Mettre à jour le statut d'une recommandation (alias)",
    deprecated=True,
)
async def update_recommandation_alias(
    id_recommandation: int,
    payload: RecommandationUpdate,
    user: CurrentUser,
    db: DbSession,
) -> RecommandationResponse:
    reco = await AlerteService(db).update_recommandation(user, id_recommandation, payload)
    return RecommandationResponse.model_validate(reco)
