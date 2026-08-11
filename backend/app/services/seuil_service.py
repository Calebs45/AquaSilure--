"""Seuil configuration service."""

from __future__ import annotations

from typing import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies.deps import ensure_exploitation_access
from app.core.exceptions import ConflictError, NotFoundError, ValidationAppError
from app.models.enums import RoleMembre
from app.models.seuil import Seuil
from app.models.utilisateur import Utilisateur
from app.repositories.bassin_repo import BassinRepository
from app.repositories.seuil_repo import SeuilRepository
from app.schemas.seuil import SeuilCreate, SeuilUpdate


class SeuilService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repo = SeuilRepository(session)
        self.bassins = BassinRepository(session)

    async def _access(self, user: Utilisateur, id_bassin: int, write: bool = False):
        bassin = await self.bassins.get(id_bassin)
        if bassin is None:
            raise NotFoundError("Bassin introuvable")
        roles = (
            [RoleMembre.PROPRIETAIRE, RoleMembre.GESTIONNAIRE, RoleMembre.TECHNICIEN]
            if write
            else None
        )
        await ensure_exploitation_access(
            self.session, bassin.id_exploitation, user, allowed_roles=roles
        )
        return bassin

    async def create(self, user: Utilisateur, data: SeuilCreate) -> Seuil:
        await self._access(user, data.id_bassin, write=True)
        existing = await self.repo.get_by_bassin_type(data.id_bassin, data.type_parametre)
        if existing is not None:
            raise ConflictError("Un seuil existe déjà pour ce paramètre sur ce bassin")
        seuil = Seuil(
            id_bassin=data.id_bassin,
            type_parametre=data.type_parametre,
            avertissement_min=data.avertissement_min,
            avertissement_max=data.avertissement_max,
            critique_min=data.critique_min,
            critique_max=data.critique_max,
            unite=data.unite,
            est_actif=data.est_actif,
        )
        return await self.repo.add(seuil)

    async def list_by_bassin(self, user: Utilisateur, id_bassin: int) -> Sequence[Seuil]:
        await self._access(user, id_bassin, write=False)
        return await self.repo.list_by_bassin(id_bassin)

    async def update(self, user: Utilisateur, id_seuil: int, data: SeuilUpdate) -> Seuil:
        seuil = await self.repo.get(id_seuil)
        if seuil is None:
            raise NotFoundError("Seuil introuvable")
        await self._access(user, seuil.id_bassin, write=True)

        # Merge then validate ranges
        a_min = data.avertissement_min if data.avertissement_min is not None else seuil.avertissement_min
        a_max = data.avertissement_max if data.avertissement_max is not None else seuil.avertissement_max
        c_min = data.critique_min if data.critique_min is not None else seuil.critique_min
        c_max = data.critique_max if data.critique_max is not None else seuil.critique_max

        if a_min is not None and a_max is not None and a_min >= a_max:
            raise ValidationAppError("avertissement_min doit être < avertissement_max")
        if c_min is not None and c_max is not None and c_min >= c_max:
            raise ValidationAppError("critique_min doit être < critique_max")
        if c_min is not None and a_min is not None and c_min >= a_min:
            raise ValidationAppError("critique_min doit être < avertissement_min")
        if c_max is not None and a_max is not None and c_max <= a_max:
            raise ValidationAppError("critique_max doit être > avertissement_max")

        if data.avertissement_min is not None:
            seuil.avertissement_min = data.avertissement_min
        if data.avertissement_max is not None:
            seuil.avertissement_max = data.avertissement_max
        if data.critique_min is not None:
            seuil.critique_min = data.critique_min
        if data.critique_max is not None:
            seuil.critique_max = data.critique_max
        if data.unite is not None:
            seuil.unite = data.unite
        if data.est_actif is not None:
            seuil.est_actif = data.est_actif
        await self.session.flush()
        await self.session.refresh(seuil)
        return seuil

    async def delete(self, user: Utilisateur, id_seuil: int) -> None:
        seuil = await self.repo.get(id_seuil)
        if seuil is None:
            raise NotFoundError("Seuil introuvable")
        await self._access(user, seuil.id_bassin, write=True)
        # Soft-disable preferred for history, but allow hard delete of config
        seuil.est_actif = False
        await self.session.flush()
