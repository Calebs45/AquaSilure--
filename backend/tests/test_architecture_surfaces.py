"""Tests architecture métier / technicien / codes utilitaires."""

import pytest

from app.core.exceptions import ForbiddenError
from app.models.enums import RoleMembre, RolePlateforme
from app.models.utilisateur import Utilisateur
from app.services.authorization_service import (
    MANAGE_USERS_ROLES,
    AuthorizationService,
)
from app.services.parametres_bassin_service import ParametresBassinService
from app.utils.codes import (
    generate_activation_code,
    generate_capteur_code,
    libelle_capteur,
)


def test_activation_code_format():
    code = generate_activation_code()
    assert code.startswith("AQS-")
    parts = code.split("-")
    assert len(parts) == 3
    assert len(parts[1]) == 4 and len(parts[2]) == 4


def test_capteur_code_and_libelle():
    assert generate_capteur_code("TEMPERATURE", 1) == "TEMP-001"
    assert libelle_capteur("PH") == "pH"


def test_only_owner_manages_users():
    assert MANAGE_USERS_ROLES == frozenset({RoleMembre.PROPRIETAIRE})


def test_tech_guard():
    svc = AuthorizationService(session=None)  # type: ignore[arg-type]
    client = Utilisateur(
        prenom="A",
        nom="B",
        email="a@example.com",
        mot_de_passe_hash="x",
        est_actif=True,
        role_plateforme=RolePlateforme.CLIENT,
    )
    client.id_utilisateur = 1
    with pytest.raises(ForbiddenError) as ei:
        svc.require_technicien_plateforme(client)
    assert ei.value.code == "technician_only"

    tech = Utilisateur(
        prenom="T",
        nom="E",
        email="t@example.com",
        mot_de_passe_hash="x",
        est_actif=True,
        role_plateforme=RolePlateforme.TECHNICIEN_AQUASILURE,
    )
    tech.id_utilisateur = 2
    assert svc.require_technicien_plateforme(tech) is tech


def test_derive_thresholds():
    a_min, a_max, c_min, c_max = ParametresBassinService._derive_thresholds(24.0, 30.0)
    assert a_min == 24.0 and a_max == 30.0
    assert c_min is not None and c_min < 24.0
    assert c_max is not None and c_max > 30.0
