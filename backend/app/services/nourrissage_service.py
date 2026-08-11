"""Nourrissage service."""

from __future__ import annotations

from typing import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies.deps import ensure_exploitation_access
from app.core.exceptions import BadRequestError, NotFoundError
from app.models.enums import RoleMembre
from app.models.nourrissage import Nourrissage
from app.models.utilisateur import Utilisateur
from app.repositories.bassin_repo import BassinRepository
from app.repositories.nourrissage_repo import NourrissageRepository
from app.repositories.station_repo import StationRepository
from app.schemas.nourrissage import NourrissageCreate, NourrissageUpdate


class NourrissageService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repo = NourrissageRepository(session)
        self.bassins = BassinRepository(session)
        self.stations = StationRepository(session)

    async def _access(self, user: Utilisateur, id_bassin: int, write: bool = False):
        bassin = await self.bassins.get(id_bassin)
        if bassin is None:
            raise NotFoundError("Bassin introuvable")
        roles = (
            [
                RoleMembre.PROPRIETAIRE,
                RoleMembre.GESTIONNAIRE,
                RoleMembre.TECHNICIEN,
            ]
            if write
            else None
        )
        await ensure_exploitation_access(
            self.session, bassin.id_exploitation, user, allowed_roles=roles
        )
        return bassin

    async def create(self, user: Utilisateur, data: NourrissageCreate) -> Nourrissage:
        await self._access(user, data.id_bassin, write=True)
        if data.id_station is not None:
            station = await self.stations.get(data.id_station)
            if station is None:
                raise NotFoundError("Station introuvable")
            if station.id_bassin != data.id_bassin:
                raise BadRequestError("La station n'appartient pas au bassin indiqué")

        if data.date_fin and data.date_debut and data.date_fin < data.date_debut:
            raise BadRequestError("date_fin doit être >= date_debut")

        entity = Nourrissage(
            id_bassin=data.id_bassin,
            id_station=data.id_station,
            id_utilisateur=user.id_utilisateur,
            quantite_g=data.quantite_g,
            mode=data.mode,
            date_prevue=data.date_prevue,
            date_debut=data.date_debut,
            date_fin=data.date_fin,
            statut=data.statut,
        )
        return await self.repo.add(entity)

    async def list_by_bassin(
        self, user: Utilisateur, id_bassin: int, offset: int = 0, limit: int = 50
    ) -> Sequence[Nourrissage]:
        await self._access(user, id_bassin)
        return await self.repo.list_by_bassin(id_bassin, offset=offset, limit=limit)

    async def get(self, user: Utilisateur, id_nourrissage: int) -> Nourrissage:
        entity = await self.repo.get(id_nourrissage)
        if entity is None:
            raise NotFoundError("Nourrissage introuvable")
        await self._access(user, entity.id_bassin)
        return entity

    async def update(
        self, user: Utilisateur, id_nourrissage: int, data: NourrissageUpdate
    ) -> Nourrissage:
        entity = await self.get(user, id_nourrissage)
        await self._access(user, entity.id_bassin, write=True)

        if data.id_station is not None:
            station = await self.stations.get(data.id_station)
            if station is None:
                raise NotFoundError("Station introuvable")
            if station.id_bassin != entity.id_bassin:
                raise BadRequestError("La station n'appartient pas au bassin indiqué")
            entity.id_station = data.id_station

        if data.quantite_g is not None:
            entity.quantite_g = data.quantite_g
        if data.mode is not None:
            entity.mode = data.mode
        if data.date_prevue is not None:
            entity.date_prevue = data.date_prevue
        if data.date_debut is not None:
            entity.date_debut = data.date_debut
        if data.date_fin is not None:
            entity.date_fin = data.date_fin
        if data.statut is not None:
            entity.statut = data.statut

        debut = entity.date_debut
        fin = entity.date_fin
        if debut and fin and fin < debut:
            raise BadRequestError("date_fin doit être >= date_debut")

        await self.session.flush()
        await self.session.refresh(entity)
        return entity
