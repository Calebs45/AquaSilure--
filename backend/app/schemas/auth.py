"""Auth request / response schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field

from app.models.enums import RolePlateforme
from app.schemas.common import ORMModel


class RegisterRequest(BaseModel):
    prenom: str = Field(..., min_length=1, max_length=80)
    nom: str = Field(..., min_length=1, max_length=80)
    email: EmailStr
    mot_de_passe: str = Field(..., min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    mot_de_passe: str = Field(..., min_length=1, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    role_plateforme: RolePlateforme = RolePlateforme.CLIENT


class RefreshRequest(BaseModel):
    refresh_token: str


class LogoutRequest(BaseModel):
    """Optional body — refresh token to revoke (access is taken from Authorization)."""

    refresh_token: Optional[str] = None


class UserResponse(ORMModel):
    id_utilisateur: int
    prenom: str
    nom: str
    email: EmailStr
    est_actif: bool
    role_plateforme: RolePlateforme = RolePlateforme.CLIENT
    date_creation: datetime
    date_modification: datetime


class UserPublicResponse(BaseModel):
    """Profil public minimal (recherche pour invitation)."""

    id_utilisateur: int
    prenom: str
    nom: str
    email: EmailStr


class UserUpdateRequest(BaseModel):
    prenom: Optional[str] = Field(default=None, min_length=1, max_length=80)
    nom: Optional[str] = Field(default=None, min_length=1, max_length=80)


class PasswordChangeRequest(BaseModel):
    mot_de_passe_actuel: str = Field(..., min_length=1)
    nouveau_mot_de_passe: str = Field(..., min_length=8, max_length=128)
