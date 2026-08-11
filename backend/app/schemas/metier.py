"""DTOs métier destinés au frontend client (sans détails techniques IoT)."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, Field

from app.models.enums import (
    EtatBienEtre,
    GraviteAlerte,
    StatutAlerte,
    StatutBassin,
    StatutStation,
    TypeCapteur,
)
from app.schemas.common import ORMModel


# ---- Stations (vue client) -------------------------------------------


class CapteurMetierResponse(BaseModel):
    id_capteur: int
    type_capteur: TypeCapteur
    libelle: str
    unite: str
    statut: str
    derniere_valeur: Optional[float] = None
    date_derniere_mesure: Optional[datetime] = None


class StationMetierResponse(BaseModel):
    id_station: int
    nom: str
    id_bassin: int
    statut: StatutStation
    en_ligne: bool
    derniere_communication: Optional[datetime] = None
    version_firmware: Optional[str] = None
    capteurs: List[CapteurMetierResponse] = Field(default_factory=list)


class StationMetierUpdate(BaseModel):
    """Seul le nom d'affichage est modifiable côté client."""

    nom: Optional[str] = Field(default=None, min_length=1, max_length=120)


# ---- Invitation appairage --------------------------------------------


class InvitationStationCreate(BaseModel):
    id_bassin: int
    duree_heures: int = Field(default=48, ge=1, le=168)


class InvitationStationResponse(BaseModel):
    id_invitation: int
    id_bassin: int
    code_activation: str
    statut: str
    date_expiration: datetime
    date_creation: datetime
    message: str = (
        "Communiquez ce code au technicien / saisissez-le sur la station ESP32."
    )


# ---- Paramètres bassin (seuils fonctionnels) -------------------------


class ParametreBassinItem(BaseModel):
    type_parametre: TypeCapteur
    minimum: Optional[float] = None
    maximum: Optional[float] = None
    unite: str
    est_actif: bool = True


class ParametresBassinUpdate(BaseModel):
    """Objectifs fonctionnels — le backend dérive avertissement/critique."""

    parametres: List[ParametreBassinItem] = Field(..., min_length=1)


class ParametresBassinResponse(BaseModel):
    id_bassin: int
    parametres: List[ParametreBassinItem]


# ---- Alertes (pas de création manuelle côté métier) ------------------


class AlerteMetierResponse(ORMModel):
    id_alerte: int
    id_bassin: int
    type_alerte: str
    gravite: GraviteAlerte
    titre: str
    message: str
    valeur_detectee: Optional[float] = None
    statut: StatutAlerte
    date_creation: datetime
    date_prise_en_compte: Optional[datetime] = None
    date_resolution: Optional[datetime] = None


class AlerteStatutUpdate(BaseModel):
    statut: StatutAlerte


# ---- Mesures lecture -------------------------------------------------


class MesureMetierResponse(BaseModel):
    id_mesure: int
    type_capteur: TypeCapteur
    libelle_capteur: str
    valeur: float
    unite: str
    qualite: str
    date_mesure: datetime


# ---- Bassin résumé ---------------------------------------------------


class BassinMetierSummary(BaseModel):
    id_bassin: int
    nom: str
    statut: StatutBassin
    espece: str
    nb_stations: int = 0
    stations_en_ligne: int = 0
    alertes_ouvertes: int = 0
    dernier_score_ibt: Optional[Decimal] = None
    dernier_etat: Optional[EtatBienEtre] = None
