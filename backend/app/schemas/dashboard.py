"""Dashboard aggregate DTOs."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Dict, List, Optional

from pydantic import BaseModel, Field

from app.models.enums import EtatBienEtre, GraviteAlerte, StatutAlerte, StatutStation
from app.schemas.common import ORMModel


class DashboardCounters(BaseModel):
    exploitations: int = 0
    bassins: int = 0
    stations: int = 0
    stations_en_ligne: int = 0
    capteurs: int = 0
    alertes_ouvertes: int = 0
    alertes_critiques: int = 0
    nourrissages_aujourdhui: int = 0


class DerniereMesureItem(BaseModel):
    id_bassin: int
    nom_bassin: str
    id_station: int
    identifiant_station: str
    id_capteur: int
    code_capteur: str
    type_capteur: str
    unite: str
    id_mesure: Optional[int] = None
    valeur: Optional[float] = None
    qualite: Optional[str] = None
    date_mesure: Optional[datetime] = None


class AlerteResume(ORMModel):
    id_alerte: int
    id_bassin: int
    type_alerte: str
    gravite: GraviteAlerte
    titre: str
    statut: StatutAlerte
    date_creation: datetime
    valeur_detectee: Optional[float] = None


class IbtPoint(BaseModel):
    id_analyse: int
    id_bassin: int
    score_ibt: Decimal
    etat: EtatBienEtre
    date_analyse: datetime


class StationStatusItem(BaseModel):
    id_station: int
    identifiant_station: str
    nom: str
    id_bassin: int
    statut: StatutStation
    derniere_activite: Optional[datetime] = None
    version_firmware: Optional[str] = None


class DashboardOverview(BaseModel):
    """Vue d'ensemble pour le tableau de bord web."""

    generated_at: datetime
    id_exploitation: Optional[int] = None
    counters: DashboardCounters
    ibt_moyen: Optional[float] = Field(
        default=None, description="Moyenne des derniers scores IBT par bassin"
    )
    etat_global: Optional[EtatBienEtre] = None
    repartition_etats: Dict[str, int] = Field(default_factory=dict)
    alertes_actives: List[AlerteResume] = Field(default_factory=list)
    dernieres_mesures: List[DerniereMesureItem] = Field(default_factory=list)
    stations: List[StationStatusItem] = Field(default_factory=list)
    historique_ibt: List[IbtPoint] = Field(default_factory=list)


class HistoriqueMesuresPoint(BaseModel):
    date_mesure: datetime
    valeur: float
    qualite: str
    code_capteur: str
    type_capteur: str


class HistoriqueMesuresResponse(BaseModel):
    id_bassin: int
    type_capteur: Optional[str] = None
    points: List[HistoriqueMesuresPoint]
