"""Dashboard aggregation service — read models for the web UI."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Sequence

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import ForbiddenError, NotFoundError
from app.dependencies.deps import ensure_exploitation_access
from app.models.alerte import Alerte
from app.models.analyse_bien_etre import AnalyseBienEtre
from app.models.bassin import Bassin
from app.models.capteur import Capteur
from app.models.enums import EtatBienEtre, GraviteAlerte, RoleMembre, StatutAlerte, StatutStation
from app.models.lot_acquisition import LotAcquisition
from app.models.mesure import Mesure
from app.models.nourrissage import Nourrissage
from app.models.station import Station
from app.models.utilisateur import Utilisateur
from app.repositories.bassin_repo import BassinRepository
from app.repositories.exploitation_repo import ExploitationRepository
from app.schemas.dashboard import (
    AlerteResume,
    DashboardCounters,
    DashboardOverview,
    DerniereMesureItem,
    HistoriqueMesuresPoint,
    HistoriqueMesuresResponse,
    IbtPoint,
    StationStatusItem,
)


def _etat_from_score(score: Optional[float]) -> Optional[EtatBienEtre]:
    if score is None:
        return None
    if score >= 85:
        return EtatBienEtre.EXCELLENT
    if score >= 70:
        return EtatBienEtre.BON
    if score >= 45:
        return EtatBienEtre.A_SURVEILLER
    return EtatBienEtre.CRITIQUE


class DashboardService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.bassins = BassinRepository(session)
        self.exploitations = ExploitationRepository(session)

    async def _user_bassin_ids(
        self, user: Utilisateur, id_exploitation: Optional[int]
    ) -> List[int]:
        if id_exploitation is not None:
            await ensure_exploitation_access(self.session, id_exploitation, user)
            rows = await self.bassins.list_by_exploitation(id_exploitation)
            return [b.id_bassin for b in rows]

        # All bassins across active memberships
        pairs = await self.exploitations.list_for_user(user.id_utilisateur)
        ids: List[int] = []
        for exp, _role, _actif in pairs:
            rows = await self.bassins.list_by_exploitation(exp.id_exploitation)
            ids.extend(b.id_bassin for b in rows)
        return ids

    async def overview(
        self,
        user: Utilisateur,
        id_exploitation: Optional[int] = None,
        alertes_limit: int = 10,
        ibt_history_limit: int = 30,
    ) -> DashboardOverview:
        bassin_ids = await self._user_bassin_ids(user, id_exploitation)
        now = datetime.now(timezone.utc).replace(tzinfo=None)

        counters = DashboardCounters()

        # Exploitations count
        pairs = await self.exploitations.list_for_user(user.id_utilisateur)
        if id_exploitation is not None:
            counters.exploitations = 1
        else:
            counters.exploitations = len(pairs)

        counters.bassins = len(bassin_ids)

        if not bassin_ids:
            return DashboardOverview(
                generated_at=now,
                id_exploitation=id_exploitation,
                counters=counters,
            )

        # Stations
        st_result = await self.session.execute(
            select(Station).where(Station.id_bassin.in_(bassin_ids))
        )
        stations = list(st_result.scalars().all())
        counters.stations = len(stations)
        counters.stations_en_ligne = sum(
            1 for s in stations if s.statut == StatutStation.EN_LIGNE
        )
        station_ids = [s.id_station for s in stations]

        # Capteurs
        if station_ids:
            cap_count = await self.session.execute(
                select(func.count()).select_from(Capteur).where(
                    Capteur.id_station.in_(station_ids)
                )
            )
            counters.capteurs = int(cap_count.scalar_one())

        # Alertes ouvertes / critiques
        al_open = await self.session.execute(
            select(func.count()).select_from(Alerte).where(
                Alerte.id_bassin.in_(bassin_ids),
                Alerte.statut.in_([StatutAlerte.OUVERTE, StatutAlerte.PRISE_EN_COMPTE]),
            )
        )
        counters.alertes_ouvertes = int(al_open.scalar_one())

        al_crit = await self.session.execute(
            select(func.count()).select_from(Alerte).where(
                Alerte.id_bassin.in_(bassin_ids),
                Alerte.statut.in_([StatutAlerte.OUVERTE, StatutAlerte.PRISE_EN_COMPTE]),
                Alerte.gravite == GraviteAlerte.CRITIQUE,
            )
        )
        counters.alertes_critiques = int(al_crit.scalar_one())

        # Nourrissages today
        day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        nour_count = await self.session.execute(
            select(func.count()).select_from(Nourrissage).where(
                Nourrissage.id_bassin.in_(bassin_ids),
                Nourrissage.date_creation >= day_start,
            )
        )
        counters.nourrissages_aujourdhui = int(nour_count.scalar_one())

        # Active alerts list
        al_rows = await self.session.execute(
            select(Alerte)
            .where(
                Alerte.id_bassin.in_(bassin_ids),
                Alerte.statut.in_([StatutAlerte.OUVERTE, StatutAlerte.PRISE_EN_COMPTE]),
            )
            .order_by(Alerte.date_creation.desc())
            .limit(alertes_limit)
        )
        alertes_actives = [
            AlerteResume.model_validate(a) for a in al_rows.scalars().all()
        ]

        # Latest IBT per bassin + history
        hist_rows = await self.session.execute(
            select(AnalyseBienEtre)
            .where(AnalyseBienEtre.id_bassin.in_(bassin_ids))
            .order_by(AnalyseBienEtre.date_analyse.desc())
            .limit(ibt_history_limit)
        )
        analyses = list(hist_rows.scalars().all())
        historique_ibt = [
            IbtPoint(
                id_analyse=a.id_analyse,
                id_bassin=a.id_bassin,
                score_ibt=a.score_ibt,
                etat=a.etat,
                date_analyse=a.date_analyse,
            )
            for a in analyses
        ]

        # Latest score per bassin for average
        latest_by_bassin: Dict[int, AnalyseBienEtre] = {}
        for a in analyses:
            if a.id_bassin not in latest_by_bassin:
                latest_by_bassin[a.id_bassin] = a

        scores = [float(a.score_ibt) for a in latest_by_bassin.values()]
        ibt_moyen = round(sum(scores) / len(scores), 2) if scores else None
        etat_global = _etat_from_score(ibt_moyen)

        repartition: Dict[str, int] = {e.value: 0 for e in EtatBienEtre}
        for a in latest_by_bassin.values():
            repartition[a.etat.value] = repartition.get(a.etat.value, 0) + 1

        # Stations status
        station_items = [
            StationStatusItem(
                id_station=s.id_station,
                identifiant_station=s.identifiant_station,
                nom=s.nom,
                id_bassin=s.id_bassin,
                statut=s.statut,
                derniere_activite=s.derniere_activite,
                version_firmware=s.version_firmware,
            )
            for s in stations
        ]

        # Latest measures — try SQL view first, fallback to query
        dernieres = await self._latest_measures(bassin_ids)

        return DashboardOverview(
            generated_at=now,
            id_exploitation=id_exploitation,
            counters=counters,
            ibt_moyen=ibt_moyen,
            etat_global=etat_global,
            repartition_etats=repartition,
            alertes_actives=alertes_actives,
            dernieres_mesures=dernieres,
            stations=station_items,
            historique_ibt=historique_ibt,
        )

    async def _latest_measures(self, bassin_ids: List[int]) -> List[DerniereMesureItem]:
        if not bassin_ids:
            return []
        try:
            # Prefer DB view when available
            placeholders = ", ".join(str(int(i)) for i in bassin_ids)
            result = await self.session.execute(
                text(
                    f"SELECT * FROM vue_dernieres_mesures "
                    f"WHERE id_bassin IN ({placeholders}) "
                    f"ORDER BY date_mesure DESC"
                )
            )
            rows = result.mappings().all()
            return [
                DerniereMesureItem(
                    id_bassin=int(r["id_bassin"]),
                    nom_bassin=str(r["nom_bassin"]),
                    id_station=int(r["id_station"]),
                    identifiant_station=str(r["identifiant_station"]),
                    id_capteur=int(r["id_capteur"]),
                    code_capteur=str(r["code_capteur"]),
                    type_capteur=str(r["type_capteur"]),
                    unite=str(r["unite"]),
                    id_mesure=int(r["id_mesure"]) if r["id_mesure"] is not None else None,
                    valeur=float(r["valeur"]) if r["valeur"] is not None else None,
                    qualite=str(r["qualite"]) if r["qualite"] is not None else None,
                    date_mesure=r["date_mesure"],
                )
                for r in rows
            ]
        except Exception:
            # Fallback without view (e.g. unit tests / partial schema)
            await self.session.rollback()
            return await self._latest_measures_fallback(bassin_ids)

    async def _latest_measures_fallback(
        self, bassin_ids: List[int]
    ) -> List[DerniereMesureItem]:
        stmt = (
            select(
                Bassin.id_bassin,
                Bassin.nom.label("nom_bassin"),
                Station.id_station,
                Station.identifiant_station,
                Capteur.id_capteur,
                Capteur.code_capteur,
                Capteur.type_capteur,
                Capteur.unite,
                Mesure.id_mesure,
                Mesure.valeur,
                Mesure.qualite,
                LotAcquisition.date_mesure,
            )
            .join(Station, Station.id_bassin == Bassin.id_bassin)
            .join(Capteur, Capteur.id_station == Station.id_station)
            .outerjoin(Mesure, Mesure.id_capteur == Capteur.id_capteur)
            .outerjoin(LotAcquisition, LotAcquisition.id_lot == Mesure.id_lot)
            .where(Bassin.id_bassin.in_(bassin_ids))
            .order_by(Capteur.id_capteur, LotAcquisition.date_mesure.desc())
        )
        result = await self.session.execute(stmt)
        seen = set()
        items: List[DerniereMesureItem] = []
        for row in result.all():
            if row.id_capteur in seen:
                continue
            seen.add(row.id_capteur)
            items.append(
                DerniereMesureItem(
                    id_bassin=row.id_bassin,
                    nom_bassin=row.nom_bassin,
                    id_station=row.id_station,
                    identifiant_station=row.identifiant_station,
                    id_capteur=row.id_capteur,
                    code_capteur=row.code_capteur,
                    type_capteur=row.type_capteur.value
                    if hasattr(row.type_capteur, "value")
                    else str(row.type_capteur),
                    unite=row.unite,
                    id_mesure=row.id_mesure,
                    valeur=float(row.valeur) if row.valeur is not None else None,
                    qualite=row.qualite.value
                    if row.qualite is not None and hasattr(row.qualite, "value")
                    else (str(row.qualite) if row.qualite else None),
                    date_mesure=row.date_mesure,
                )
            )
        return items

    async def historique_mesures(
        self,
        user: Utilisateur,
        id_bassin: int,
        type_capteur: Optional[str] = None,
        hours: int = 24,
        limit: int = 500,
    ) -> HistoriqueMesuresResponse:
        bassin = await self.bassins.get(id_bassin)
        if bassin is None:
            raise NotFoundError("Bassin introuvable")
        await ensure_exploitation_access(self.session, bassin.id_exploitation, user)

        since = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(hours=hours)
        stmt = (
            select(
                LotAcquisition.date_mesure,
                Mesure.valeur,
                Mesure.qualite,
                Capteur.code_capteur,
                Capteur.type_capteur,
            )
            .join(Capteur, Capteur.id_capteur == Mesure.id_capteur)
            .join(Station, Station.id_station == Capteur.id_station)
            .join(LotAcquisition, LotAcquisition.id_lot == Mesure.id_lot)
            .where(
                Station.id_bassin == id_bassin,
                LotAcquisition.date_mesure >= since,
            )
            .order_by(LotAcquisition.date_mesure.asc())
            .limit(limit)
        )
        if type_capteur:
            stmt = stmt.where(Capteur.type_capteur == type_capteur)

        result = await self.session.execute(stmt)
        points = [
            HistoriqueMesuresPoint(
                date_mesure=row.date_mesure,
                valeur=float(row.valeur),
                qualite=row.qualite.value if hasattr(row.qualite, "value") else str(row.qualite),
                code_capteur=row.code_capteur,
                type_capteur=row.type_capteur.value
                if hasattr(row.type_capteur, "value")
                else str(row.type_capteur),
            )
            for row in result.all()
        ]
        return HistoriqueMesuresResponse(
            id_bassin=id_bassin,
            type_capteur=type_capteur,
            points=points,
        )
