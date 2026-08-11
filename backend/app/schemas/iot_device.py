"""Payloads ESP32 / découverte matérielle (surface technique IoT)."""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator

from app.models.enums import QualiteMesure, TypeCapteur
from app.schemas.iot import LotIngestResponse


class CapteurDiscoveryItem(BaseModel):
    type_capteur: TypeCapteur
    unite: str = Field(..., min_length=1, max_length=20)
    modele: Optional[str] = Field(default=None, max_length=100)
    gpio: Optional[str] = Field(default=None, max_length=30)
    code_capteur: Optional[str] = Field(
        default=None,
        max_length=50,
        description="Optionnel — généré automatiquement si absent",
    )


class StationRegisterRequest(BaseModel):
    """Appairage ESP32 via code d'activation propriétaire."""

    code_activation: str = Field(..., min_length=6, max_length=32)
    numero_serie: str = Field(..., min_length=3, max_length=100)
    adresse_mac: str = Field(..., min_length=8, max_length=30)
    version_firmware: Optional[str] = Field(default=None, max_length=50)
    nom_suggere: Optional[str] = Field(default=None, max_length=120)
    capteurs: List[CapteurDiscoveryItem] = Field(default_factory=list)

    @field_validator("code_activation")
    @classmethod
    def normalize_code(cls, v: str) -> str:
        return v.strip().upper()

    @field_validator("adresse_mac")
    @classmethod
    def normalize_mac(cls, v: str) -> str:
        return v.strip().upper().replace("-", ":")


class StationRegisterResponse(BaseModel):
    id_station: int
    identifiant_station: str
    api_key: str = Field(..., description="Clé API en clair — une seule fois")
    id_bassin: int
    nom: str
    capteurs_crees: int
    message: str = "Station enregistrée"


class CapteurDiscoveryRequest(BaseModel):
    """Découverte / sync capteurs après installation."""

    capteurs: List[CapteurDiscoveryItem] = Field(..., min_length=1)


class CapteurDiscoveryResponse(BaseModel):
    id_station: int
    crees: int
    mis_a_jour: int
    total: int


class MesureIoTItem(BaseModel):
    code_capteur: Optional[str] = None
    type_capteur: Optional[TypeCapteur] = None
    valeur: float
    qualite: QualiteMesure = QualiteMesure.VALIDE


class MesuresIoTRequest(BaseModel):
    identifiant_lot: str = Field(..., min_length=1, max_length=150)
    date_mesure: datetime
    mesures: List[MesureIoTItem] = Field(..., min_length=1)


class HeartbeatIoTRequest(BaseModel):
    version_firmware: Optional[str] = Field(default=None, max_length=50)
    rssi_wifi: Optional[int] = None
    batterie_pct: Optional[float] = Field(default=None, ge=0, le=100)
    tension_v: Optional[float] = Field(default=None, ge=0)
    uptime_secondes: Optional[int] = Field(default=None, ge=0)
    ssid: Optional[str] = Field(default=None, max_length=64)
    ip_locale: Optional[str] = Field(default=None, max_length=45)
    message: Optional[str] = Field(default=None, max_length=500)


class EventIoTRequest(BaseModel):
    niveau: str = "INFO"
    type_evenement: str = Field(..., max_length=80)
    message: str


class ConfigurationAckRequest(BaseModel):
    version_configuration_bassin: int = Field(..., ge=1)
    statut: str = Field(..., pattern="^(RECEIVED|APPLIED|ACKNOWLEDGED|ERROR)$")
    erreur: Optional[str] = Field(default=None, max_length=2000)


class StationConfigIoTResponse(BaseModel):
    id_station: int
    identifiant_station: str
    nom: str
    id_bassin: int
    configuration_bassin_version: Optional[int] = None
    configuration_station_version: Optional[int] = None
    id_deploiement: Optional[int] = None
    intervalle_mesure_sec: int = 60
    intervalle_upload_sec: int = 300
    intervalle_heartbeat_sec: int = 30
    timezone: str = "Africa/Douala"
    capteurs: List[dict]
    seuils: List[dict]
    serveur_time_utc: datetime
