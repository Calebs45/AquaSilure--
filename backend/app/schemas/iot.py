"""IoT ingestion schemas (station → backend)."""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator

from app.models.enums import QualiteMesure, TypeCapteur
from app.schemas.common import ORMModel


class MesureIngestItem(BaseModel):
    """One sensor reading inside a batch."""

    code_capteur: str = Field(..., min_length=1, max_length=50)
    valeur: float
    qualite: QualiteMesure = QualiteMesure.VALIDE


class LotIngestRequest(BaseModel):
    """Payload sent by ESP32 / station firmware."""

    identifiant_lot: str = Field(..., min_length=1, max_length=150)
    date_mesure: datetime
    mesures: List[MesureIngestItem] = Field(..., min_length=1)

    @field_validator("mesures")
    @classmethod
    def unique_codes(cls, v: List[MesureIngestItem]) -> List[MesureIngestItem]:
        codes = [m.code_capteur for m in v]
        if len(codes) != len(set(codes)):
            raise ValueError("codes capteur en double dans le lot")
        return v


class MesureResponse(ORMModel):
    id_mesure: int
    id_lot: int
    id_capteur: int
    valeur: float
    qualite: QualiteMesure
    date_creation: datetime


class LotResponse(ORMModel):
    id_lot: int
    id_station: int
    identifiant_lot: str
    date_mesure: datetime
    date_reception: datetime
    statut: str
    mesures: List[MesureResponse] = []


class LotIngestResponse(BaseModel):
    id_lot: int
    identifiant_lot: str
    statut: str
    nb_mesures: int
    id_analyse: Optional[int] = None
    score_ibt: Optional[float] = None
    etat: Optional[str] = None
    alertes_creees: int = 0
    message: str = "Lot reçu et traité"


class JournalStationCreate(BaseModel):
    niveau: str
    type_evenement: str = Field(..., max_length=80)
    message: str


class JournalStationResponse(ORMModel):
    id_journal: int
    id_station: int
    niveau: str
    type_evenement: str
    message: str
    date_creation: datetime
