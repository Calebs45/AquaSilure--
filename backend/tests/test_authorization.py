"""Unit tests for RBAC matrix and membership domain rules (no DB)."""

from app.core.exceptions import (
    LastOwnerError,
    SelfActivationError,
    SelfDeactivationError,
    UnauthorizedMemberError,
)
from app.models.enums import RoleMembre
from app.services.authorization_service import (
    MANAGE_ALERTE_ROLES,
    MANAGE_BASSIN_ROLES,
    MANAGE_USERS_ROLES,
)


def test_only_owner_manages_users():
    assert MANAGE_USERS_ROLES == frozenset({RoleMembre.PROPRIETAIRE})
    assert RoleMembre.GESTIONNAIRE not in MANAGE_USERS_ROLES
    assert RoleMembre.OBSERVATEUR not in MANAGE_USERS_ROLES


def test_gestionnaire_can_manage_bassins_not_users():
    assert RoleMembre.GESTIONNAIRE in MANAGE_BASSIN_ROLES
    assert RoleMembre.GESTIONNAIRE not in MANAGE_USERS_ROLES


def test_observateur_read_only_matrix():
    assert RoleMembre.OBSERVATEUR not in MANAGE_USERS_ROLES
    assert RoleMembre.OBSERVATEUR not in MANAGE_BASSIN_ROLES
    assert RoleMembre.OBSERVATEUR not in MANAGE_ALERTE_ROLES


def test_self_deactivation_error_message():
    err = SelfDeactivationError()
    assert err.status_code == 400
    assert err.code == "self_deactivation"


def test_self_activation_error():
    err = SelfActivationError()
    assert err.status_code == 400
    assert err.code == "self_activation"


def test_last_owner_error_conflict():
    err = LastOwnerError()
    assert err.status_code == 409
    assert err.code == "last_owner"


def test_unauthorized_member_error():
    err = UnauthorizedMemberError()
    assert err.status_code == 403
    assert err.code == "unauthorized_member"
