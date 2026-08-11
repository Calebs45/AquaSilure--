"""Nourrissage schemas."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field

from app.models.enums import ModeNourrissage, StatutNourrissage
from app.schemas.common import ORMModel


class NourrissageCreate(BaseModel):
    id_bassin: int
    quantite_g: Decimal = Field(..., gt=0)
    mode: ModeNourrissage
    id_station: Optional[int] = None
    date_prevue: Optional[datetime] = None
    date_debut: Optional[datetime] = None
    date_fin: Optional[datetime] = None
    statut: StatutNourrissage = StatutNourrissage.EN_ATTENTE


class NourrissageUpdate(BaseModel):
    quantite_g: Optional[Decimal] = Field(default=None, gt=0)
    mode: Optional[ModeNourrissage] = None
    date_prevue: Optional[datetime] = None
    date_debut: Optional[datetime] = None
    date_fin: Optional[datetime] = None
    statut: Optional[StatutNourrissage] = None
    id_station: Optional[int] = None


class NourrissageResponse(ORMModel):
    id_nourrissage: int
    id_bassin: int
    id_station: Optional[int] = None
    id_utilisateur: Optional[int] = None
    quantite_g: Decimal
    mode: ModeNourrissage
    date_prevue: Optional[datetime] = None
    date_debut: Optional[datetime] = None
    date_fin: Optional[datetime] = None
    statut: StatutNourrissage
    date_creation: datetime
    date_modification: datetime
