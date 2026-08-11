"""Schemas dedicated to the ESP32 / station-facing API surface."""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field

from app.models.enums import NiveauJournal, QualiteMesure, StatutCapteur, TypeCapteur
from app.schemas.common import ORMModel
from app.schemas.iot import LotIngestRequest, LotIngestResponse, MesureIngestItem


class StationAuthRequest(BaseModel):
    """Optional explicit auth body (headers remain the primary mechanism)."""

    identifiant_station: str = Field(..., min_length=3, max_length=100)
    api_key: str = Field(..., min_length=8)


class StationAuthResponse(BaseModel):
    authenticated: bool
    id_station: int
    identifiant_station: str
    id_bassin: int
    statut: str
    message: str = "Station authentifiée"


class StationConfigCapteur(BaseModel):
    code_capteur: str
    type_capteur: TypeCapteur
    unite: str
    gpio: Optional[str] = None
    statut: StatutCapteur
    modele: Optional[str] = None


class StationConfigSeuil(BaseModel):
    type_parametre: TypeCapteur
    avertissement_min: Optional[float] = None
    avertissement_max: Optional[float] = None
    critique_min: Optional[float] = None
    critique_max: Optional[float] = None
    unite: str


class StationConfigResponse(BaseModel):
    """Configuration pushed to the ESP32 firmware."""

    id_station: int
    identifiant_station: str
    nom: str
    id_bassin: int
    nom_bassin: str
    version_firmware: Optional[str] = None
    statut: str
    intervalle_mesure_sec: int = 60
    intervalle_heartbeat_sec: int = 30
    capteurs: List[StationConfigCapteur] = Field(default_factory=list)
    seuils: List[StationConfigSeuil] = Field(default_factory=list)
    serveur_time_utc: datetime


class StationLogCreate(BaseModel):
    niveau: NiveauJournal = NiveauJournal.INFO
    type_evenement: str = Field(..., min_length=1, max_length=80)
    message: str = Field(..., min_length=1)


class StationLogResponse(ORMModel):
    id_journal: int
    id_station: int
    niveau: NiveauJournal
    type_evenement: str
    message: str
    date_creation: datetime


# Re-export ingest types for a single import surface
__all__ = [
    "StationAuthRequest",
    "StationAuthResponse",
    "StationConfigCapteur",
    "StationConfigSeuil",
    "StationConfigResponse",
    "StationLogCreate",
    "StationLogResponse",
    "LotIngestRequest",
    "LotIngestResponse",
    "MesureIngestItem",
    "QualiteMesure",
]
