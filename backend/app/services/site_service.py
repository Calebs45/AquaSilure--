"""Gestion des sites (Exploitation → Site → Bassin)."""

from __future__ import annotations

from typing import List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError
from app.models.site import Site
from app.models.utilisateur import Utilisateur
from app.schemas.supervision import SiteCreate, SiteUpdate
from app.services.authorization_service import AuthorizationService


class SiteService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.authz = AuthorizationService(session)

    async def create(self, user: Utilisateur, data: SiteCreate) -> Site:
        await self.authz.can_manage_exploitation(user, data.id_exploitation)
        existing = await self.session.execute(
            select(Site).where(
                Site.id_exploitation == data.id_exploitation,
                Site.nom == data.nom.strip(),
            )
        )
        if existing.scalar_one_or_none():
            raise ConflictError("Un site avec ce nom existe déjà")
        site = Site(
            id_exploitation=data.id_exploitation,
            nom=data.nom.strip(),
            code_site=data.code_site,
            localisation=data.localisation,
            description=data.description,
            latitude=data.latitude,
            longitude=data.longitude,
            est_actif=True,
        )
        self.session.add(site)
        await self.session.flush()
        await self.session.refresh(site)
        return site

    async def list_by_exploitation(
        self, user: Utilisateur, id_exploitation: int
    ) -> List[Site]:
        await self.authz.can_read(user, id_exploitation)
        result = await self.session.execute(
            select(Site)
            .where(Site.id_exploitation == id_exploitation)
            .order_by(Site.nom)
        )
        return list(result.scalars().all())

    async def get(self, user: Utilisateur, id_site: int) -> Site:
        site = await self.session.get(Site, id_site)
        if site is None:
            raise NotFoundError("Site introuvable")
        await self.authz.can_read(user, site.id_exploitation)
        return site

    async def update(self, user: Utilisateur, id_site: int, data: SiteUpdate) -> Site:
        site = await self.get(user, id_site)
        await self.authz.can_manage_exploitation(user, site.id_exploitation)
        if data.nom is not None:
            site.nom = data.nom.strip()
        if data.code_site is not None:
            site.code_site = data.code_site
        if data.localisation is not None:
            site.localisation = data.localisation
        if data.description is not None:
            site.description = data.description
        if data.latitude is not None:
            site.latitude = data.latitude
        if data.longitude is not None:
            site.longitude = data.longitude
        if data.est_actif is not None:
            site.est_actif = data.est_actif
        await self.session.flush()
        await self.session.refresh(site)
        return site
