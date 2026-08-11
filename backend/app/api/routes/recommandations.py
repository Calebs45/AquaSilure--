"""Recommandation routes."""

from fastapi import APIRouter

from app.dependencies.deps import CurrentUser, DbSession
from app.schemas.analyse import RecommandationResponse, RecommandationUpdate
from app.services.alerte_service import AlerteService

router = APIRouter()


@router.patch(
    "/{id_recommandation}",
    response_model=RecommandationResponse,
    summary="Mettre à jour le statut d'une recommandation",
)
async def update_recommandation(
    id_recommandation: int,
    payload: RecommandationUpdate,
    user: CurrentUser,
    db: DbSession,
) -> RecommandationResponse:
    reco = await AlerteService(db).update_recommandation(user, id_recommandation, payload)
    return RecommandationResponse.model_validate(reco)


@router.get(
    "/{id_recommandation}",
    response_model=RecommandationResponse,
    summary="Détail d'une recommandation",
)
async def get_recommandation(
    id_recommandation: int,
    user: CurrentUser,
    db: DbSession,
) -> RecommandationResponse:
    # Reuse update path access control via service get chain
    from app.core.exceptions import NotFoundError
    from app.repositories.analyse_repo import AnalyseRepository, RecommandationRepository

    reco = await RecommandationRepository(db).get(id_recommandation)
    if reco is None:
        raise NotFoundError("Recommandation introuvable")
    analyse = await AnalyseRepository(db).get(reco.id_analyse)
    if analyse is None:
        raise NotFoundError("Analyse liée introuvable")
    await AlerteService(db).get_analyse(user, analyse.id_analyse)
    return RecommandationResponse.model_validate(reco)
