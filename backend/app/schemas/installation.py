"""Technician installation and firmware configuration deployment DTOs."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class InstallationResponse(BaseModel):
    id_installation: int
    id_bassin: int
    id_invitation: Optional[int] = None
    id_station: Optional[int] = None
    id_technicien: Optional[int] = None
    id_configuration_bassin: Optional[int] = None
    statut: str
    notes: Optional[str] = None
    resultat_test_json: Optional[str] = None
    date_debut: Optional[datetime] = None
    date_fin: Optional[datetime] = None
    date_creation: datetime
    nom_bassin: Optional[str] = None
    nom_exploitation: Optional[str] = None
    code_installation: Optional[str] = None
    configuration_version: Optional[int] = None

    model_config = {"from_attributes": True}


class InstallationStartRequest(BaseModel):
    notes: Optional[str] = Field(default=None, max_length=2000)


class InstallationCompleteRequest(BaseModel):
    notes: Optional[str] = Field(default=None, max_length=2000)
    resultat_test_json: Optional[str] = Field(default=None, max_length=10000)


class ConfigurationAckRequest(BaseModel):
    version_configuration_bassin: int = Field(..., ge=1)
    statut: str = Field(..., pattern="^(RECEIVED|APPLIED|ACKNOWLEDGED|ERROR)$")
    erreur: Optional[str] = Field(default=None, max_length=2000)
