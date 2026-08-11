"""Bassin schemas."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field

from app.models.enums import StatutBassin
from app.schemas.common import ORMModel


class BassinCreate(BaseModel):
    id_exploitation: int
    id_site: Optional[int] = None
    id_espece: Optional[int] = None
    nom: str = Field(..., min_length=1, max_length=120)
    code_bassin: Optional[str] = Field(default=None, max_length=50)
    type_bassin: Optional[str] = Field(default=None, max_length=80)
    espece: str = Field(default="Clarias gariepinus", max_length=150)
    volume_m3: Optional[Decimal] = Field(default=None, gt=0)
    profondeur_m: Optional[Decimal] = Field(default=None, gt=0)
    profondeur_max_m: Optional[Decimal] = Field(default=None, gt=0)
    superficie_m2: Optional[Decimal] = Field(default=None, gt=0)
    description: Optional[str] = None
    capacite_poissons: Optional[int] = Field(default=None, ge=0)
    nombre_poissons: Optional[int] = Field(default=None, ge=0)
    date_mise_en_service: Optional[date] = None
    statut: StatutBassin = StatutBassin.ACTIF


class BassinUpdate(BaseModel):
    id_site: Optional[int] = None
    id_espece: Optional[int] = None
    nom: Optional[str] = Field(default=None, min_length=1, max_length=120)
    code_bassin: Optional[str] = Field(default=None, max_length=50)
    type_bassin: Optional[str] = Field(default=None, max_length=80)
    espece: Optional[str] = Field(default=None, max_length=150)
    volume_m3: Optional[Decimal] = Field(default=None, gt=0)
    profondeur_m: Optional[Decimal] = Field(default=None, gt=0)
    profondeur_max_m: Optional[Decimal] = Field(default=None, gt=0)
    superficie_m2: Optional[Decimal] = Field(default=None, gt=0)
    description: Optional[str] = None
    capacite_poissons: Optional[int] = Field(default=None, ge=0)
    nombre_poissons: Optional[int] = Field(default=None, ge=0)
    date_mise_en_service: Optional[date] = None
    statut: Optional[StatutBassin] = None


class BassinResponse(ORMModel):
    id_bassin: int
    id_exploitation: int
    id_site: Optional[int] = None
    id_espece: Optional[int] = None
    nom: str
    code_bassin: Optional[str] = None
    type_bassin: Optional[str] = None
    espece: str
    volume_m3: Optional[Decimal] = None
    profondeur_m: Optional[Decimal] = None
    profondeur_max_m: Optional[Decimal] = None
    superficie_m2: Optional[Decimal] = None
    description: Optional[str] = None
    capacite_poissons: Optional[int] = None
    nombre_poissons: Optional[int] = None
    date_mise_en_service: Optional[date] = None
    statut: StatutBassin
    statut_operationnel: str = "CONFIGURATION_REQUIRED"
    date_creation: datetime
    date_modification: datetime
