"""
MemberService business-rule tests with lightweight fakes (no MySQL).

Covers:
- self deactivate → 400
- self activate → 400
- last owner deactivate → 409
- non-owner cannot manage users → 403
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.core.exceptions import (
    LastOwnerError,
    SelfActivationError,
    SelfDeactivationError,
    UnauthorizedMemberError,
)
from app.models.enums import RoleMembre
from app.models.membre_exploitation import MembreExploitation
from app.models.utilisateur import Utilisateur
from app.schemas.exploitation import MembreCreate, MembreRoleUpdate
from app.services.member_service import MemberService


def _user(uid: int, email: str = "u@example.com") -> Utilisateur:
    u = Utilisateur(
        prenom="P",
        nom="N",
        email=email,
        mot_de_passe_hash="x",
        est_actif=True,
    )
    u.id_utilisateur = uid
    return u


def _member(
    exp: int, uid: int, role: RoleMembre, actif: bool = True
) -> MembreExploitation:
    m = MembreExploitation(
        id_exploitation=exp,
        id_utilisateur=uid,
        role=role,
        est_actif=actif,
    )
    m.date_adhesion = datetime(2026, 1, 1)
    return m


class FakeAuthz:
    def __init__(self, actor_role: RoleMembre, owners: int = 1) -> None:
        self.actor_role = actor_role
        self.owners = owners
        self.calls: List[str] = []

    async def can_manage_users(self, user, id_exploitation):
        self.calls.append("can_manage_users")
        if self.actor_role != RoleMembre.PROPRIETAIRE:
            raise UnauthorizedMemberError()
        return _member(id_exploitation, user.id_utilisateur, self.actor_role)

    async def can_read(self, user, id_exploitation):
        return _member(id_exploitation, user.id_utilisateur, self.actor_role)

    async def count_active_owners(self, id_exploitation: int) -> int:
        return self.owners


class FakeMembreRepo:
    def __init__(self, store: Dict[Tuple[int, int], MembreExploitation]) -> None:
        self.store = store

    async def get_membership(self, id_exp, id_user):
        return self.store.get((id_exp, id_user))

    async def add(self, entity):
        self.store[(entity.id_exploitation, entity.id_utilisateur)] = entity
        return entity

    async def delete(self, entity):
        self.store.pop((entity.id_exploitation, entity.id_utilisateur), None)

    async def list_membres(self, id_exp, actifs_only=False):
        return []


class FakeUserRepo:
    def __init__(self, users: Dict[int, Utilisateur]) -> None:
        self.users = users
        self.by_email = {u.email: u for u in users.values()}

    async def get(self, uid):
        return self.users.get(uid)

    async def get_by_email(self, email):
        return self.by_email.get(email.lower().strip())


class FakeSession:
    async def flush(self):
        return None

    async def refresh(self, obj):
        return None

    def add(self, obj):
        return None


def _build_service(
    actor_role: RoleMembre,
    store: Dict[Tuple[int, int], MembreExploitation],
    users: Dict[int, Utilisateur],
    owners: int = 1,
) -> MemberService:
    svc = MemberService(FakeSession())  # type: ignore[arg-type]
    svc.authz = FakeAuthz(actor_role, owners=owners)  # type: ignore[assignment]
    svc.membres = FakeMembreRepo(store)  # type: ignore[assignment]
    svc.users = FakeUserRepo(users)  # type: ignore[assignment]
    svc.audit = MagicMock()
    svc.audit.log = AsyncMock(return_value=None)
    svc.notifications = MagicMock()
    svc.notifications.notify = AsyncMock(return_value=None)
    return svc


@pytest.mark.asyncio
async def test_owner_deactivates_technicien_ok():
    owner = _user(1, "owner@example.com")
    tech = _user(2, "tech@example.com")
    store = {
        (10, 1): _member(10, 1, RoleMembre.PROPRIETAIRE),
        (10, 2): _member(10, 2, RoleMembre.TECHNICIEN),
    }
    svc = _build_service(RoleMembre.PROPRIETAIRE, store, {1: owner, 2: tech}, owners=1)
    result = await svc.deactivate_member(owner, 10, 2)
    assert result.est_actif is False
    assert store[(10, 2)].est_actif is False
    svc.audit.log.assert_awaited()
    svc.notifications.notify.assert_awaited()


@pytest.mark.asyncio
async def test_technicien_cannot_deactivate_owner():
    owner = _user(1, "owner@example.com")
    tech = _user(2, "tech@example.com")
    store = {
        (10, 1): _member(10, 1, RoleMembre.PROPRIETAIRE),
        (10, 2): _member(10, 2, RoleMembre.TECHNICIEN),
    }
    svc = _build_service(RoleMembre.TECHNICIEN, store, {1: owner, 2: tech})
    with pytest.raises(UnauthorizedMemberError):
        await svc.deactivate_member(tech, 10, 1)


@pytest.mark.asyncio
async def test_owner_cannot_self_deactivate():
    owner = _user(1)
    store = {(10, 1): _member(10, 1, RoleMembre.PROPRIETAIRE)}
    svc = _build_service(RoleMembre.PROPRIETAIRE, store, {1: owner}, owners=1)
    with pytest.raises(SelfDeactivationError):
        await svc.deactivate_member(owner, 10, 1)


@pytest.mark.asyncio
async def test_last_owner_deactivate_conflict():
    owner = _user(1)
    other_owner = _user(2, "o2@example.com")
    # Only one active owner in count, target is that owner
    store = {
        (10, 1): _member(10, 1, RoleMembre.PROPRIETAIRE),
        (10, 2): _member(10, 2, RoleMembre.PROPRIETAIRE),
    }
    svc = _build_service(
        RoleMembre.PROPRIETAIRE, store, {1: owner, 2: other_owner}, owners=1
    )
    with pytest.raises(LastOwnerError):
        await svc.deactivate_member(owner, 10, 2)


@pytest.mark.asyncio
async def test_owner_reactivates_technicien():
    owner = _user(1)
    tech = _user(2, "tech@example.com")
    store = {
        (10, 1): _member(10, 1, RoleMembre.PROPRIETAIRE),
        (10, 2): _member(10, 2, RoleMembre.TECHNICIEN, actif=False),
    }
    svc = _build_service(RoleMembre.PROPRIETAIRE, store, {1: owner, 2: tech})
    result = await svc.activate_member(owner, 10, 2)
    assert result.est_actif is True


@pytest.mark.asyncio
async def test_cannot_self_activate():
    owner = _user(1)
    store = {(10, 1): _member(10, 1, RoleMembre.PROPRIETAIRE, actif=False)}
    svc = _build_service(RoleMembre.PROPRIETAIRE, store, {1: owner})
    with pytest.raises(SelfActivationError):
        await svc.activate_member(owner, 10, 1)


@pytest.mark.asyncio
async def test_change_role_last_owner_blocked():
    owner = _user(1)
    store = {(10, 1): _member(10, 1, RoleMembre.PROPRIETAIRE)}
    # actor is another owner id=3 managing id=1 who is sole owner
    actor = _user(3, "a@example.com")
    store[(10, 3)] = _member(10, 3, RoleMembre.PROPRIETAIRE)
    users = {1: owner, 3: actor}
    svc = _build_service(RoleMembre.PROPRIETAIRE, store, users, owners=1)
    with pytest.raises(LastOwnerError):
        await svc.change_role(
            actor, 10, 1, MembreRoleUpdate(role=RoleMembre.TECHNICIEN)
        )


@pytest.mark.asyncio
async def test_invite_member_ok():
    owner = _user(1)
    newbie = _user(5, "new@example.com")
    store = {(10, 1): _member(10, 1, RoleMembre.PROPRIETAIRE)}
    svc = _build_service(
        RoleMembre.PROPRIETAIRE, store, {1: owner, 5: newbie}, owners=1
    )
    result = await svc.invite_member(
        owner, 10, MembreCreate(email="new@example.com", role=RoleMembre.OBSERVATEUR)
    )
    assert result.id_utilisateur == 5
    assert result.role == RoleMembre.OBSERVATEUR
    assert (10, 5) in store
