"""DTOs surface Technicien AquaSilure (maintenance matérielle)."""

from __future__ import annotations

from datetime import date, datetime
from typing import List, Optional

from pydantic import BaseModel, Field

from app.models.enums import StatutCapteur, StatutStation, TypeCapteur
from app.schemas.common import ORMModel


class CapteurTechResponse(ORMModel):
    id_capteur: int
    id_station: int
    code_capteur: str
    type_capteur: TypeCapteur
    modele: Optional[str] = None
    unite: str
    gpio: Optional[str] = None
    statut: StatutCapteur
    date_calibrage: Optional[datetime] = None
    date_creation: datetime
    date_modification: datetime


class CapteurTechUpdate(BaseModel):
    modele: Optional[str] = Field(default=None, max_length=100)
    gpio: Optional[str] = Field(default=None, max_length=30)
    statut: Optional[StatutCapteur] = None
    date_calibrage: Optional[datetime] = None
    unite: Optional[str] = Field(default=None, max_length=20)


class StationTechResponse(ORMModel):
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
    capteurs: List[CapteurTechResponse] = Field(default_factory=list)


class StationTechUpdate(BaseModel):
    nom: Optional[str] = Field(default=None, max_length=120)
    statut: Optional[StatutStation] = None
    version_firmware: Optional[str] = Field(default=None, max_length=50)


class StationTechCreated(StationTechResponse):
    api_key: str


class JournalTechResponse(ORMModel):
    id_journal: int
    id_station: int
    niveau: str
    type_evenement: str
    message: str
    date_creation: datetime


class RotateKeyResponse(BaseModel):
    id_station: int
    api_key: str
    message: str = "Nouvelle clé API — conservez-la, elle ne sera plus affichée."
