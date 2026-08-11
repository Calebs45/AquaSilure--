"""Analyse, recommandation and alerte schemas."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, Field

from app.models.enums import (
    CategorieRecommandation,
    EtatBienEtre,
    GraviteAlerte,
    PrioriteRecommandation,
    StatutAlerte,
    StatutRecommandation,
)
from app.schemas.common import ORMModel


class RecommandationResponse(ORMModel):
    id_recommandation: int
    id_analyse: int
    categorie: CategorieRecommandation
    priorite: PrioriteRecommandation
    message: str
    confiance: Optional[Decimal] = None
    benefice_attendu: Optional[str] = None
    delai_recommande: Optional[str] = None
    statut: StatutRecommandation
    date_creation: datetime
    date_modification: datetime


class RecommandationUpdate(BaseModel):
    statut: StatutRecommandation


class AnalyseResponse(ORMModel):
    id_analyse: int
    id_bassin: int
    id_lot: int
    score_ibt: Decimal
    etat: EtatBienEtre
    version_moteur: str
    date_analyse: datetime
    recommandations: List[RecommandationResponse] = []


class AlerteResponse(ORMModel):
    id_alerte: int
    id_bassin: int
    id_capteur: Optional[int] = None
    id_mesure: Optional[int] = None
    id_analyse: Optional[int] = None
    id_utilisateur_prise_en_compte: Optional[int] = None
    id_utilisateur_resolution: Optional[int] = None
    type_alerte: str
    gravite: GraviteAlerte
    titre: str
    message: str
    valeur_detectee: Optional[float] = None
    statut: StatutAlerte
    date_creation: datetime
    date_prise_en_compte: Optional[datetime] = None
    date_resolution: Optional[datetime] = None


class AlerteUpdate(BaseModel):
    """Transition de statut d'une alerte."""

    statut: StatutAlerte


class AlerteCreateManual(BaseModel):
    id_bassin: int
    type_alerte: str = Field(..., max_length=80)
    gravite: GraviteAlerte
    titre: str = Field(..., max_length=150)
    message: str
    id_capteur: Optional[int] = None
    valeur_detectee: Optional[float] = None
