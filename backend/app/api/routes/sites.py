"""CRUD Sites (Exploitation → Site → Bassin)."""

from typing import List

from fastapi import APIRouter, Query, status

from app.dependencies.deps import CurrentUser, DbSession
from app.schemas.supervision import SiteCreate, SiteResponse, SiteUpdate
from app.services.site_service import SiteService

router = APIRouter()


@router.post(
    "",
    response_model=SiteResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Créer un site",
    tags=["Métier — Sites"],
)
async def create_site(
    payload: SiteCreate, user: CurrentUser, db: DbSession
) -> SiteResponse:
    site = await SiteService(db).create(user, payload)
    return SiteResponse.model_validate(site)


@router.get(
    "",
    response_model=List[SiteResponse],
    summary="Lister les sites d'une exploitation",
    tags=["Métier — Sites"],
)
async def list_sites(
    user: CurrentUser,
    db: DbSession,
    id_exploitation: int = Query(...),
) -> List[SiteResponse]:
    items = await SiteService(db).list_by_exploitation(user, id_exploitation)
    return [SiteResponse.model_validate(s) for s in items]


@router.get(
    "/{id_site}",
    response_model=SiteResponse,
    summary="Détail d'un site",
    tags=["Métier — Sites"],
)
async def get_site(id_site: int, user: CurrentUser, db: DbSession) -> SiteResponse:
    site = await SiteService(db).get(user, id_site)
    return SiteResponse.model_validate(site)


@router.patch(
    "/{id_site}",
    response_model=SiteResponse,
    summary="Modifier un site",
    tags=["Métier — Sites"],
)
async def update_site(
    id_site: int, payload: SiteUpdate, user: CurrentUser, db: DbSession
) -> SiteResponse:
    site = await SiteService(db).update(user, id_site, payload)
    return SiteResponse.model_validate(site)
