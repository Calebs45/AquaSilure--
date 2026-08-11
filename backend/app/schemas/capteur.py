"""Capteur schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.models.enums import StatutCapteur, TypeCapteur
from app.schemas.common import ORMModel


class CapteurCreate(BaseModel):
    id_station: int
    code_capteur: str = Field(..., min_length=1, max_length=50)
    type_capteur: TypeCapteur
    modele: Optional[str] = Field(default=None, max_length=100)
    unite: str = Field(..., min_length=1, max_length=20)
    gpio: Optional[str] = Field(default=None, max_length=30)
    statut: StatutCapteur = StatutCapteur.ACTIF


class CapteurUpdate(BaseModel):
    code_capteur: Optional[str] = Field(default=None, min_length=1, max_length=50)
    modele: Optional[str] = Field(default=None, max_length=100)
    unite: Optional[str] = Field(default=None, min_length=1, max_length=20)
    gpio: Optional[str] = Field(default=None, max_length=30)
    statut: Optional[StatutCapteur] = None
    date_calibrage: Optional[datetime] = None


class CapteurResponse(ORMModel):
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
