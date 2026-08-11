"""Alertes métier — lecture + prise en compte / résolution (pas de création manuelle)."""

from typing import List, Optional

from fastapi import APIRouter, Query

from app.core.exceptions import ForbiddenError
from app.dependencies.deps import CurrentUser, DbSession
from app.models.enums import StatutAlerte
from app.schemas.analyse import AlerteResponse, AlerteUpdate
from app.services.alerte_service import AlerteService

router = APIRouter()


@router.get(
    "",
    response_model=List[AlerteResponse],
    summary="Lister les alertes d'un bassin",
    tags=["Métier — Alertes"],
)
async def list_alertes(
    user: CurrentUser,
    db: DbSession,
    id_bassin: int = Query(...),
    statut: Optional[StatutAlerte] = Query(default=None),
    actives_only: bool = Query(default=False),
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
) -> List[AlerteResponse]:
    svc = AlerteService(db)
    if actives_only:
        items = await svc.list_actives(user, id_bassin, offset=offset, limit=limit)
    else:
        items = await svc.list_by_bassin(
            user, id_bassin, statut=statut, offset=offset, limit=limit
        )
    return [AlerteResponse.model_validate(a) for a in items]


@router.get(
    "/{id_alerte}",
    response_model=AlerteResponse,
    summary="Détail d'une alerte",
    tags=["Métier — Alertes"],
)
async def get_alerte(
    id_alerte: int, user: CurrentUser, db: DbSession
) -> AlerteResponse:
    alerte = await AlerteService(db).get(user, id_alerte)
    return AlerteResponse.model_validate(alerte)


@router.patch(
    "/{id_alerte}",
    response_model=AlerteResponse,
    summary="Prendre en compte / résoudre une alerte",
    tags=["Métier — Alertes"],
)
async def update_alerte(
    id_alerte: int,
    payload: AlerteUpdate,
    user: CurrentUser,
    db: DbSession,
) -> AlerteResponse:
    alerte = await AlerteService(db).update_statut(user, id_alerte, payload)
    return AlerteResponse.model_validate(alerte)


@router.post(
    "",
    include_in_schema=False,
    deprecated=True,
)
async def create_alerte_forbidden() -> None:
    raise ForbiddenError(
        "Les alertes sont générées automatiquement par le moteur IBT "
        "lors de l'ingestion des mesures IoT."
    )
