"""Rapports métier MVP — agrégats simples pour le dashboard client."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Query
from sqlalchemy import func, select

from app.core.exceptions import NotFoundError
from app.dependencies.deps import CurrentUser, DbSession
from app.models.alerte import Alerte
from app.models.analyse_bien_etre import AnalyseBienEtre
from app.models.enums import StatutAlerte
from app.models.nourrissage import Nourrissage
from app.repositories.bassin_repo import BassinRepository
from app.services.authorization_service import AuthorizationService

router = APIRouter()


@router.get(
    "/bassin/{id_bassin}/synthese",
    summary="Rapport de synthèse d'un bassin (période glissante)",
    tags=["Métier — Rapports"],
)
async def rapport_synthese_bassin(
    id_bassin: int,
    user: CurrentUser,
    db: DbSession,
    jours: int = Query(7, ge=1, le=90),
) -> Dict[str, Any]:
    bassin = await BassinRepository(db).get(id_bassin)
    if bassin is None:
        raise NotFoundError("Bassin introuvable")
    await AuthorizationService(db).can_read(user, bassin.id_exploitation)

    since = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=jours)

    analyses = (
        await db.execute(
            select(AnalyseBienEtre)
            .where(
                AnalyseBienEtre.id_bassin == id_bassin,
                AnalyseBienEtre.date_analyse >= since,
            )
            .order_by(AnalyseBienEtre.date_analyse.desc())
        )
    ).scalars().all()

    scores = [float(a.score_ibt) for a in analyses]
    ibt_moyen = round(sum(scores) / len(scores), 2) if scores else None
    ibt_min = min(scores) if scores else None
    ibt_max = max(scores) if scores else None

    alertes_total = await db.execute(
        select(func.count()).select_from(Alerte).where(
            Alerte.id_bassin == id_bassin,
            Alerte.date_creation >= since,
        )
    )
    alertes_ouvertes = await db.execute(
        select(func.count()).select_from(Alerte).where(
            Alerte.id_bassin == id_bassin,
            Alerte.statut.in_([StatutAlerte.OUVERTE, StatutAlerte.PRISE_EN_COMPTE]),
        )
    )
    nourrissages = await db.execute(
        select(func.count()).select_from(Nourrissage).where(
            Nourrissage.id_bassin == id_bassin,
            Nourrissage.date_creation >= since,
        )
    )

    historique: List[dict] = [
        {
            "date": a.date_analyse.isoformat() if a.date_analyse else None,
            "score_ibt": float(a.score_ibt),
            "etat": a.etat.value if hasattr(a.etat, "value") else str(a.etat),
        }
        for a in list(analyses)[:50]
    ]

    return {
        "id_bassin": id_bassin,
        "nom_bassin": bassin.nom,
        "periode_jours": jours,
        "depuis": since.isoformat(),
        "ibt_moyen": ibt_moyen,
        "ibt_min": ibt_min,
        "ibt_max": ibt_max,
        "nb_analyses": len(scores),
        "alertes_periode": int(alertes_total.scalar_one()),
        "alertes_ouvertes": int(alertes_ouvertes.scalar_one()),
        "nourrissages_periode": int(nourrissages.scalar_one()),
        "historique_ibt": historique,
    }
