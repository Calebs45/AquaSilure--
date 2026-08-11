"""Bassin management service."""

from __future__ import annotations

from typing import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError
from app.dependencies.deps import ensure_exploitation_access
from app.models.bassin import Bassin
from app.models.enums import RoleMembre
from app.models.referentiel import Espece
from app.models.utilisateur import Utilisateur
from app.repositories.bassin_repo import BassinRepository
from app.schemas.bassin import BassinCreate, BassinUpdate


class BassinService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repo = BassinRepository(session)

    async def create(self, user: Utilisateur, data: BassinCreate) -> Bassin:
        await ensure_exploitation_access(
            self.session,
            data.id_exploitation,
            user,
            allowed_roles=[RoleMembre.PROPRIETAIRE, RoleMembre.GESTIONNAIRE],
        )
        reference_species = None
        if data.id_espece is not None:
            reference_species = await self.session.get(Espece, data.id_espece)
            if reference_species is None or not reference_species.est_actif:
                raise NotFoundError("Espèce active introuvable")

        existing = await self.repo.get_by_exploitation_nom(
            data.id_exploitation, data.nom.strip()
        )
        if existing is not None:
            raise ConflictError("Un bassin avec ce nom existe déjà dans l'exploitation")

        bassin = Bassin(
            id_exploitation=data.id_exploitation,
            id_site=data.id_site,
            id_espece=data.id_espece,
            nom=data.nom.strip(),
            code_bassin=data.code_bassin,
            type_bassin=data.type_bassin,
            espece=reference_species.nom_scientifique if reference_species is not None else data.espece,
            volume_m3=data.volume_m3,
            profondeur_m=data.profondeur_m,
            profondeur_max_m=data.profondeur_max_m,
            superficie_m2=data.superficie_m2,
            description=data.description,
            capacite_poissons=data.capacite_poissons,
            nombre_poissons=data.nombre_poissons,
            date_mise_en_service=data.date_mise_en_service,
            statut=data.statut,
        )
        return await self.repo.add(bassin)

    async def list_by_exploitation(
        self, user: Utilisateur, id_exploitation: int
    ) -> Sequence[Bassin]:
        await ensure_exploitation_access(self.session, id_exploitation, user)
        return await self.repo.list_by_exploitation(id_exploitation)

    async def get(self, user: Utilisateur, id_bassin: int) -> Bassin:
        bassin = await self.repo.get(id_bassin)
        if bassin is None:
            raise NotFoundError("Bassin introuvable")
        await ensure_exploitation_access(self.session, bassin.id_exploitation, user)
        return bassin

    async def update(self, user: Utilisateur, id_bassin: int, data: BassinUpdate) -> Bassin:
        bassin = await self.get(user, id_bassin)
        await ensure_exploitation_access(
            self.session,
            bassin.id_exploitation,
            user,
            allowed_roles=[
                RoleMembre.PROPRIETAIRE,
                RoleMembre.GESTIONNAIRE,
                RoleMembre.TECHNICIEN,
            ],
        )
        if data.nom is not None and data.nom.strip() != bassin.nom:
            clash = await self.repo.get_by_exploitation_nom(
                bassin.id_exploitation, data.nom.strip()
            )
            if clash is not None:
                raise ConflictError("Un bassin avec ce nom existe déjà")
            bassin.nom = data.nom.strip()
        if data.id_site is not None:
            bassin.id_site = data.id_site
        if data.id_espece is not None:
            espece = await self.session.get(Espece, data.id_espece)
            if espece is None or not espece.est_actif:
                raise NotFoundError("Espèce active introuvable")
            bassin.id_espece = data.id_espece
            bassin.espece = espece.nom_scientifique
        if data.code_bassin is not None:
            bassin.code_bassin = data.code_bassin
        if data.type_bassin is not None:
            bassin.type_bassin = data.type_bassin
        if data.espece is not None:
            bassin.espece = data.espece
        if data.volume_m3 is not None:
            bassin.volume_m3 = data.volume_m3
        if data.profondeur_m is not None:
            bassin.profondeur_m = data.profondeur_m
        if data.profondeur_max_m is not None:
            bassin.profondeur_max_m = data.profondeur_max_m
        if data.superficie_m2 is not None:
            bassin.superficie_m2 = data.superficie_m2
        if data.description is not None:
            bassin.description = data.description
        if data.capacite_poissons is not None:
            bassin.capacite_poissons = data.capacite_poissons
        if data.nombre_poissons is not None:
            bassin.nombre_poissons = data.nombre_poissons
        if data.date_mise_en_service is not None:
            bassin.date_mise_en_service = data.date_mise_en_service
        if data.statut is not None:
            bassin.statut = data.statut
        await self.session.flush()
        await self.session.refresh(bassin)
        return bassin

    async def ensure_access(self, user: Utilisateur, id_bassin: int) -> Bassin:
        return await self.get(user, id_bassin)
