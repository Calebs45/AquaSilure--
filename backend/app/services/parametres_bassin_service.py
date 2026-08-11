"""Paramètres fonctionnels du bassin → seuils techniques."""

from __future__ import annotations

from typing import List

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError, ValidationAppError
from app.models.enums import TypeCapteur
from app.models.seuil import Seuil
from app.models.utilisateur import Utilisateur
from app.repositories.bassin_repo import BassinRepository
from app.repositories.seuil_repo import SeuilRepository
from app.schemas.metier import (
    ParametreBassinItem,
    ParametresBassinResponse,
    ParametresBassinUpdate,
)
from app.services.authorization_service import AuthorizationService


# Marge relative pour dériver avertissement vs critique
_WARN_MARGIN = 0.05  # 5 % de la plage vers l'intérieur pour la zone d'avertissement


class ParametresBassinService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.authz = AuthorizationService(session)
        self.bassins = BassinRepository(session)
        self.seuils = SeuilRepository(session)

    async def get(self, user: Utilisateur, id_bassin: int) -> ParametresBassinResponse:
        bassin = await self.bassins.get(id_bassin)
        if bassin is None:
            raise NotFoundError("Bassin introuvable")
        await self.authz.can_read(user, bassin.id_exploitation)
        rows = await self.seuils.list_by_bassin(id_bassin)
        params = [
            ParametreBassinItem(
                type_parametre=s.type_parametre,
                # expose functional bounds as the outer "desired" range =
                # midpoint between warn and critical when both exist, else warn
                minimum=s.avertissement_min if s.avertissement_min is not None else s.critique_min,
                maximum=s.avertissement_max if s.avertissement_max is not None else s.critique_max,
                unite=s.unite,
                est_actif=s.est_actif,
            )
            for s in rows
        ]
        return ParametresBassinResponse(id_bassin=id_bassin, parametres=params)

    async def upsert(
        self, user: Utilisateur, id_bassin: int, data: ParametresBassinUpdate
    ) -> ParametresBassinResponse:
        bassin = await self.bassins.get(id_bassin)
        if bassin is None:
            raise NotFoundError("Bassin introuvable")
        await self.authz.can_manage_parametres_bassin(user, bassin.id_exploitation)

        for p in data.parametres:
            if p.minimum is not None and p.maximum is not None and p.minimum >= p.maximum:
                raise ValidationAppError(
                    f"{p.type_parametre.value}: minimum doit être < maximum"
                )
            await self._upsert_one(id_bassin, p)

        return await self.get(user, id_bassin)

    async def _upsert_one(self, id_bassin: int, p: ParametreBassinItem) -> Seuil:
        existing = await self.seuils.get_by_bassin_type(id_bassin, p.type_parametre)
        a_min, a_max, c_min, c_max = self._derive_thresholds(p.minimum, p.maximum)

        if existing is None:
            seuil = Seuil(
                id_bassin=id_bassin,
                type_parametre=p.type_parametre,
                avertissement_min=a_min,
                avertissement_max=a_max,
                critique_min=c_min,
                critique_max=c_max,
                unite=p.unite,
                est_actif=p.est_actif,
            )
            return await self.seuils.add(seuil)

        existing.avertissement_min = a_min
        existing.avertissement_max = a_max
        existing.critique_min = c_min
        existing.critique_max = c_max
        existing.unite = p.unite
        existing.est_actif = p.est_actif
        await self.session.flush()
        await self.session.refresh(existing)
        return existing

    @staticmethod
    def _derive_thresholds(
        minimum: float | None, maximum: float | None
    ) -> tuple[float | None, float | None, float | None, float | None]:
        """
        Functional min/max become warning bounds.
        Critical bounds expand slightly outward.
        """
        a_min, a_max = minimum, maximum
        c_min = c_max = None
        if minimum is not None and maximum is not None:
            span = maximum - minimum
            margin = max(span * _WARN_MARGIN, 0.1)
            c_min = minimum - margin
            c_max = maximum + margin
        elif minimum is not None:
            c_min = minimum - abs(minimum) * _WARN_MARGIN - 0.1
        elif maximum is not None:
            c_max = maximum + abs(maximum) * _WARN_MARGIN + 0.1
        return a_min, a_max, c_min, c_max
