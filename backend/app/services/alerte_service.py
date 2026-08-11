"""Alerte and analyse read/update services."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional, Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies.deps import ensure_exploitation_access
from app.core.exceptions import BadRequestError, NotFoundError
from app.models.alerte import Alerte
from app.models.analyse_bien_etre import AnalyseBienEtre
from app.models.enums import RoleMembre, StatutAlerte, StatutRecommandation
from app.models.recommandation import Recommandation
from app.models.utilisateur import Utilisateur
from app.repositories.analyse_repo import AlerteRepository, AnalyseRepository, RecommandationRepository
from app.repositories.bassin_repo import BassinRepository
from app.schemas.analyse import AlerteCreateManual, AlerteUpdate, RecommandationUpdate


class AlerteService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.alertes = AlerteRepository(session)
        self.analyses = AnalyseRepository(session)
        self.recommandations = RecommandationRepository(session)
        self.bassins = BassinRepository(session)

    async def _bassin_access(self, user: Utilisateur, id_bassin: int, write: bool = False):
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

    async def list_by_bassin(
        self,
        user: Utilisateur,
        id_bassin: int,
        statut: Optional[StatutAlerte] = None,
        offset: int = 0,
        limit: int = 50,
    ) -> Sequence[Alerte]:
        await self._bassin_access(user, id_bassin)
        return await self.alertes.list_by_bassin(
            id_bassin, statut=statut, offset=offset, limit=limit
        )

    async def list_actives(
        self, user: Utilisateur, id_bassin: int, offset: int = 0, limit: int = 50
    ) -> Sequence[Alerte]:
        await self._bassin_access(user, id_bassin)
        return await self.alertes.list_actives(id_bassin=id_bassin, offset=offset, limit=limit)

    async def get(self, user: Utilisateur, id_alerte: int) -> Alerte:
        alerte = await self.alertes.get(id_alerte)
        if alerte is None:
            raise NotFoundError("Alerte introuvable")
        await self._bassin_access(user, alerte.id_bassin)
        return alerte

    async def update_statut(
        self, user: Utilisateur, id_alerte: int, data: AlerteUpdate
    ) -> Alerte:
        alerte = await self.get(user, id_alerte)
        await self._bassin_access(user, alerte.id_bassin, write=True)
        now = datetime.now(timezone.utc).replace(tzinfo=None)

        new_status = data.statut
        if new_status == StatutAlerte.PRISE_EN_COMPTE:
            if alerte.statut == StatutAlerte.RESOLUE:
                raise BadRequestError("Impossible de repasser une alerte résolue en prise en compte")
            alerte.statut = StatutAlerte.PRISE_EN_COMPTE
            alerte.id_utilisateur_prise_en_compte = user.id_utilisateur
            if alerte.date_prise_en_compte is None:
                alerte.date_prise_en_compte = now
        elif new_status == StatutAlerte.RESOLUE:
            alerte.statut = StatutAlerte.RESOLUE
            alerte.id_utilisateur_resolution = user.id_utilisateur
            alerte.date_resolution = now
            if alerte.date_prise_en_compte is None:
                alerte.date_prise_en_compte = now
                alerte.id_utilisateur_prise_en_compte = user.id_utilisateur
        elif new_status == StatutAlerte.OUVERTE:
            raise BadRequestError("Impossible de rouvrir une alerte via cette API")
        else:
            alerte.statut = new_status

        await self.session.flush()
        await self.session.refresh(alerte)
        return alerte

    async def create_manual(self, user: Utilisateur, data: AlerteCreateManual) -> Alerte:
        await self._bassin_access(user, data.id_bassin, write=True)
        alerte = Alerte(
            id_bassin=data.id_bassin,
            id_capteur=data.id_capteur,
            type_alerte=data.type_alerte,
            gravite=data.gravite,
            titre=data.titre,
            message=data.message,
            valeur_detectee=data.valeur_detectee,
        )
        return await self.alertes.add(alerte)

    async def list_analyses(
        self, user: Utilisateur, id_bassin: int, offset: int = 0, limit: int = 50
    ) -> Sequence[AnalyseBienEtre]:
        await self._bassin_access(user, id_bassin)
        return await self.analyses.list_by_bassin(id_bassin, offset=offset, limit=limit)

    async def get_analyse(self, user: Utilisateur, id_analyse: int) -> AnalyseBienEtre:
        analyse = await self.analyses.get(id_analyse)
        if analyse is None:
            raise NotFoundError("Analyse introuvable")
        await self._bassin_access(user, analyse.id_bassin)
        return analyse

    async def update_recommandation(
        self, user: Utilisateur, id_recommandation: int, data: RecommandationUpdate
    ) -> Recommandation:
        reco = await self.recommandations.get(id_recommandation)
        if reco is None:
            raise NotFoundError("Recommandation introuvable")
        analyse = await self.analyses.get(reco.id_analyse)
        if analyse is None:
            raise NotFoundError("Analyse liée introuvable")
        await self._bassin_access(user, analyse.id_bassin, write=True)
        reco.statut = data.statut
        await self.session.flush()
        await self.session.refresh(reco)
        return reco
