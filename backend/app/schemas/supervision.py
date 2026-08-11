"""DTOs supervision F7/F8/F9."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.models.enums import (
    EtatBienEtre,
    GraviteAlerte,
    PrioriteRecommandation,
    StatutAlerte,
    StatutBassin,
    StatutCapteur,
    StatutStation,
    TypeCapteur,
)
from app.schemas.common import ORMModel


class HealthScoreDTO(BaseModel):
    score: float
    label: str
    details: Dict[str, Any] = Field(default_factory=dict)


class MesureCarteDTO(BaseModel):
    type_capteur: TypeCapteur
    libelle: str
    unite: str
    valeur: Optional[float] = None
    valeur_precedente: Optional[float] = None
    variation: Optional[float] = None
    statut_seuil: str = "INCONNU"  # NORMAL | AVERTISSEMENT | CRITIQUE | INCONNU
    date_mesure: Optional[datetime] = None
    id_capteur: Optional[int] = None
    id_mesure: Optional[int] = None


class CapteurFiabiliteDTO(BaseModel):
    id_capteur: int
    libelle: str
    type_capteur: TypeCapteur
    statut: StatutCapteur
    health: HealthScoreDTO
    derniere_mesure: Optional[float] = None
    date_derniere_mesure: Optional[datetime] = None
    date_calibrage: Optional[datetime] = None


class AlerteLiteDTO(BaseModel):
    id_alerte: int
    gravite: GraviteAlerte
    titre: str
    message: str
    type_alerte: str
    valeur_detectee: Optional[float] = None
    statut: StatutAlerte
    date_creation: datetime


class RecommandationLiteDTO(BaseModel):
    id_recommandation: int
    priorite: PrioriteRecommandation
    categorie: str
    message: str
    confiance: Optional[float] = None
    benefice_attendu: Optional[str] = None
    delai_recommande: Optional[str] = None
    statut: str


class EvenementDTO(BaseModel):
    id_evenement: Optional[int] = None
    type_evenement: str
    niveau: str
    titre: str
    message: Optional[str] = None
    date_evenement: datetime
    id_station: Optional[int] = None
    id_capteur: Optional[int] = None


class BassinSupervisionDTO(BaseModel):
    id_bassin: int
    nom: str
    code_bassin: Optional[str] = None
    type_bassin: Optional[str] = None
    espece: str
    statut: StatutBassin
    statut_operationnel: str = "CONFIGURATION_REQUIRED"
    id_exploitation: int
    nom_exploitation: Optional[str] = None
    id_site: Optional[int] = None
    nom_site: Optional[str] = None
    volume_m3: Optional[Decimal] = None
    profondeur_m: Optional[Decimal] = None
    superficie_m2: Optional[Decimal] = None
    capacite_poissons: Optional[int] = None
    nombre_poissons: Optional[int] = None
    date_mise_en_service: Optional[date] = None

    etat_general: str
    health: HealthScoreDTO
    ibt: Optional[float] = None
    ibt_etat: Optional[EtatBienEtre] = None
    ibt_date: Optional[datetime] = None
    derniere_mesure_at: Optional[datetime] = None
    derniere_sync_station_at: Optional[datetime] = None

    mesures: List[MesureCarteDTO] = Field(default_factory=list)
    capteurs: List[CapteurFiabiliteDTO] = Field(default_factory=list)
    alertes: List[AlerteLiteDTO] = Field(default_factory=list)
    recommandations: List[RecommandationLiteDTO] = Field(default_factory=list)
    analyse_ia: Optional[str] = None
    timeline: List[EvenementDTO] = Field(default_factory=list)
    stations_resume: List[Dict[str, Any]] = Field(default_factory=list)


class StationSupervisionDTO(BaseModel):
    id_station: int
    nom: str
    identifiant_station: str
    numero_serie: Optional[str] = None
    adresse_mac: Optional[str] = None
    id_bassin: int
    nom_bassin: Optional[str] = None
    statut: StatutStation
    health: HealthScoreDTO
    version_firmware: Optional[str] = None
    derniere_activite: Optional[datetime] = None
    rssi_wifi: Optional[int] = None
    batterie_pct: Optional[float] = None
    tension_v: Optional[float] = None
    uptime_secondes: Optional[int] = None
    ssid: Optional[str] = None
    ip_locale: Optional[str] = None
    nb_redemarrages: int = 0
    date_installation: Optional[date] = None
    date_derniere_maintenance: Optional[datetime] = None
    capteurs: List[Dict[str, Any]] = Field(default_factory=list)
    flux_recent: List[Dict[str, Any]] = Field(default_factory=list)
    journaux: List[Dict[str, Any]] = Field(default_factory=list)
    timeline: List[EvenementDTO] = Field(default_factory=list)


class CapteurSupervisionDTO(BaseModel):
    id_capteur: int
    code_capteur: str
    libelle: str
    type_capteur: TypeCapteur
    unite: str
    statut: StatutCapteur
    health: HealthScoreDTO
    modele: Optional[str] = None
    fabricant: Optional[str] = None
    numero_serie: Optional[str] = None
    gpio: Optional[str] = None
    id_station: int
    nom_station: Optional[str] = None
    id_bassin: Optional[int] = None
    nom_bassin: Optional[str] = None
    valeur_actuelle: Optional[float] = None
    date_mesure: Optional[datetime] = None
    date_calibrage: Optional[datetime] = None
    date_prochaine_calibration: Optional[datetime] = None
    id_capteur_remplace: Optional[int] = None
    serie: List[Dict[str, Any]] = Field(default_factory=list)
    calibrations: List[Dict[str, Any]] = Field(default_factory=list)
    performances: Dict[str, Any] = Field(default_factory=dict)
    anomalies: List[str] = Field(default_factory=list)
    timeline: List[EvenementDTO] = Field(default_factory=list)


class SiteCreate(BaseModel):
    id_exploitation: int
    nom: str = Field(..., min_length=1, max_length=150)
    code_site: Optional[str] = Field(default=None, max_length=50)
    localisation: Optional[str] = None
    description: Optional[str] = None
    latitude: Optional[Decimal] = None
    longitude: Optional[Decimal] = None


class SiteUpdate(BaseModel):
    nom: Optional[str] = Field(default=None, min_length=1, max_length=150)
    code_site: Optional[str] = None
    localisation: Optional[str] = None
    description: Optional[str] = None
    latitude: Optional[Decimal] = None
    longitude: Optional[Decimal] = None
    est_actif: Optional[bool] = None


class SiteResponse(ORMModel):
    id_site: int
    id_exploitation: int
    nom: str
    code_site: Optional[str] = None
    localisation: Optional[str] = None
    description: Optional[str] = None
    latitude: Optional[Decimal] = None
    longitude: Optional[Decimal] = None
    est_actif: bool
    date_creation: datetime
    date_modification: datetime


class CalibrationCreate(BaseModel):
    methode: Optional[str] = Field(default=None, max_length=120)
    resultat: Optional[str] = Field(default="OK", max_length=80)
    notes: Optional[str] = None
    date_prochaine: Optional[datetime] = None


class InterventionCreate(BaseModel):
    type_intervention: str = Field(..., max_length=80)
    titre: str = Field(..., min_length=1, max_length=150)
    compte_rendu: Optional[str] = None
    pieces_remplacees: Optional[str] = None
    id_bassin: Optional[int] = None
    id_station: Optional[int] = None
    id_capteur: Optional[int] = None
    id_exploitation: Optional[int] = None


class SeriePointDTO(BaseModel):
    date_mesure: datetime
    valeur: float
    type_capteur: Optional[str] = None
    code_capteur: Optional[str] = None
    qualite: Optional[str] = None
