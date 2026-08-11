"""Seuil schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, model_validator

from app.models.enums import TypeCapteur
from app.schemas.common import ORMModel


class SeuilCreate(BaseModel):
    id_bassin: int
    type_parametre: TypeCapteur
    avertissement_min: Optional[float] = None
    avertissement_max: Optional[float] = None
    critique_min: Optional[float] = None
    critique_max: Optional[float] = None
    unite: str = Field(..., min_length=1, max_length=20)
    est_actif: bool = True

    @model_validator(mode="after")
    def validate_ranges(self) -> "SeuilCreate":
        a_min, a_max = self.avertissement_min, self.avertissement_max
        c_min, c_max = self.critique_min, self.critique_max
        if a_min is not None and a_max is not None and a_min >= a_max:
            raise ValueError("avertissement_min doit être < avertissement_max")
        if c_min is not None and c_max is not None and c_min >= c_max:
            raise ValueError("critique_min doit être < critique_max")
        if c_min is not None and a_min is not None and c_min >= a_min:
            raise ValueError("critique_min doit être < avertissement_min")
        if c_max is not None and a_max is not None and c_max <= a_max:
            raise ValueError("critique_max doit être > avertissement_max")
        return self


class SeuilUpdate(BaseModel):
    avertissement_min: Optional[float] = None
    avertissement_max: Optional[float] = None
    critique_min: Optional[float] = None
    critique_max: Optional[float] = None
    unite: Optional[str] = Field(default=None, min_length=1, max_length=20)
    est_actif: Optional[bool] = None


class SeuilResponse(ORMModel):
    id_seuil: int
    id_bassin: int
    type_parametre: TypeCapteur
    avertissement_min: Optional[float] = None
    avertissement_max: Optional[float] = None
    critique_min: Optional[float] = None
    critique_max: Optional[float] = None
    unite: str
    est_actif: bool
    date_creation: datetime
    date_modification: datetime
