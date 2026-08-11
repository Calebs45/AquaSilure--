"""Station IoT schemas."""

from __future__ import annotations

from datetime import date, datetime
from typing import List, Optional

from pydantic import BaseModel, Field

from app.models.enums import StatutStation
from app.schemas.common import ORMModel
from app.schemas.capteur import CapteurResponse


class StationCreate(BaseModel):
    id_bassin: int
    identifiant_station: str = Field(..., min_length=3, max_length=100)
    nom: str = Field(..., min_length=1, max_length=120)
    version_firmware: Optional[str] = Field(default=None, max_length=50)
    date_installation: Optional[date] = None


class StationUpdate(BaseModel):
    nom: Optional[str] = Field(default=None, min_length=1, max_length=120)
    version_firmware: Optional[str] = Field(default=None, max_length=50)
    statut: Optional[StatutStation] = None
    date_installation: Optional[date] = None


class StationResponse(ORMModel):
    id_station: int
    id_bassin: int
    identifiant_station: str
    numero_serie: Optional[str] = None
    adresse_mac: Optional[str] = None
    nom: str
    version_firmware: Optional[str] = None
    statut: StatutStation
    derniere_activite: Optional[datetime] = None
    rssi_wifi: Optional[int] = None
    date_installation: Optional[date] = None
    date_creation: datetime
    date_modification: datetime


class StationCreatedResponse(StationResponse):
    """Returned only at creation / key rotation — includes plain API key once."""

    api_key: str = Field(..., description="Clé API en clair — affichée une seule fois")


class StationDetailResponse(StationResponse):
    capteurs: List[CapteurResponse] = []


class StationHeartbeatRequest(BaseModel):
    version_firmware: Optional[str] = Field(default=None, max_length=50)
    message: Optional[str] = Field(default=None, max_length=500)
