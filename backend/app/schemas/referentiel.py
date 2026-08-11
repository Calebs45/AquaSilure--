"""Schemas for biological references and versioned basin configurations."""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field, model_validator


class EspeceCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=50)
    nom_scientifique: str = Field(..., min_length=2, max_length=150)
    nom_commun: str = Field(..., min_length=2, max_length=150)
    famille: Optional[str] = Field(default=None, max_length=120)
    description: Optional[str] = None
    image_url: Optional[str] = Field(default=None, max_length=500)
    statut_validation: str = Field(default="PROVISOIRE", pattern="^(PROVISOIRE|VALIDE|ARCHIVEE)$")
    est_actif: bool = True


class EspeceUpdate(BaseModel):
    nom_commun: Optional[str] = Field(default=None, min_length=2, max_length=150)
    famille: Optional[str] = Field(default=None, max_length=120)
    description: Optional[str] = None
    image_url: Optional[str] = Field(default=None, max_length=500)
    statut_validation: Optional[str] = Field(default=None, pattern="^(PROVISOIRE|VALIDE|ARCHIVEE)$")
    est_actif: Optional[bool] = None


class EspeceResponse(EspeceCreate):
    id_espece: int
    date_creation: datetime
    date_modification: datetime

    model_config = {"from_attributes": True}


class TypeParametreResponse(BaseModel):
    id_type_parametre: int
    code: str
    libelle: str
    description: Optional[str] = None
    unite_defaut: str
    code_capteur_legacy: Optional[str] = None
    est_actif: bool

    model_config = {"from_attributes": True}


class ParametreReferenceCreate(BaseModel):
    id_espece: int
    id_type_parametre: int
    unite: str = Field(..., min_length=1, max_length=20)
    minimum: Optional[float] = None
    maximum: Optional[float] = None
    optimum_min: Optional[float] = None
    optimum_max: Optional[float] = None
    avertissement_min: Optional[float] = None
    avertissement_max: Optional[float] = None
    critique_min: Optional[float] = None
    critique_max: Optional[float] = None
    description: Optional[str] = None
    source: Optional[str] = Field(default=None, max_length=255)
    statut_validation: str = Field(default="PROVISOIRE", pattern="^(PROVISOIRE|VALIDE|ARCHIVEE)$")
    est_actif: bool = True

    @model_validator(mode="after")
    def validate_ranges(self):
        for low, high, label in (
            (self.minimum, self.maximum, "minimum/maximum"),
            (self.optimum_min, self.optimum_max, "optimum"),
            (self.avertissement_min, self.avertissement_max, "avertissement"),
            (self.critique_min, self.critique_max, "critique"),
        ):
            if low is not None and high is not None and low >= high:
                raise ValueError(f"Plage {label} invalide : la borne min doit être inférieure à la borne max")
        return self


class ParametreReferenceResponse(ParametreReferenceCreate):
    id_parametre_reference: int
    version: int
    date_creation: datetime
    date_modification: datetime
    type_parametre: Optional[TypeParametreResponse] = None

    model_config = {"from_attributes": True}


class ConfigurationParametreInput(BaseModel):
    id_type_parametre: int
    unite: str = Field(..., min_length=1, max_length=20)
    minimum: Optional[float] = None
    maximum: Optional[float] = None
    optimum_min: Optional[float] = None
    optimum_max: Optional[float] = None
    avertissement_min: Optional[float] = None
    avertissement_max: Optional[float] = None
    critique_min: Optional[float] = None
    critique_max: Optional[float] = None
    est_actif: bool = True


class ConfigurationGenerateRequest(BaseModel):
    id_espece: int
    motif: Optional[str] = Field(default=None, max_length=2000)


class ConfigurationUpdateRequest(BaseModel):
    parametres: List[ConfigurationParametreInput] = Field(..., min_length=1)
    motif: Optional[str] = Field(default=None, max_length=2000)


class ConfigurationTransitionRequest(BaseModel):
    motif: Optional[str] = Field(default=None, max_length=2000)


class ConfigurationParametreResponse(ConfigurationParametreInput):
    id_configuration_bassin_parametre: int
    id_parametre_reference: Optional[int] = None
    type_parametre: Optional[TypeParametreResponse] = None

    model_config = {"from_attributes": True}


class ConfigurationBassinResponse(BaseModel):
    id_configuration_bassin: int
    id_bassin: int
    id_espece: int
    version: int
    statut: str
    origine: str
    motif: Optional[str] = None
    est_active: bool
    date_activation: Optional[datetime] = None
    date_creation: datetime
    parametres: List[ConfigurationParametreResponse] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class HistoriqueConfigurationResponse(BaseModel):
    id_historique_configuration: int
    id_configuration_bassin: int
    id_utilisateur: Optional[int] = None
    action: str
    motif: Optional[str] = None
    ancienne_valeur: Optional[str] = None
    nouvelle_valeur: Optional[str] = None
    date_creation: datetime

    model_config = {"from_attributes": True}
