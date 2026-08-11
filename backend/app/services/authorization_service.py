"""
AuthorizationService — RBAC métier (exploitation) + rôle plateforme technicien.

Surfaces :
  - CLIENT (propriétaire / gestionnaire / observateur) → API métier
  - TECHNICIEN_AQUASILURE → API technique maintenance
  - ESP32 → clé API station (hors de ce service)
"""

from __future__ import annotations

from typing import Optional, Sequence

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    CrossExploitationAccessError,
    ForbiddenError,
    InactiveMemberError,
    NotFoundError,
    UnauthorizedMemberError,
)
from app.models.enums import RoleMembre, RolePlateforme
from app.models.exploitation import Exploitation
from app.models.membre_exploitation import MembreExploitation
from app.models.utilisateur import Utilisateur


MANAGE_USERS_ROLES: frozenset[RoleMembre] = frozenset({RoleMembre.PROPRIETAIRE})
MANAGE_EXPLOITATION_ROLES: frozenset[RoleMembre] = frozenset(
    {RoleMembre.PROPRIETAIRE, RoleMembre.GESTIONNAIRE}
)
MANAGE_BASSIN_ROLES: frozenset[RoleMembre] = frozenset(
    {RoleMembre.PROPRIETAIRE, RoleMembre.GESTIONNAIRE}
)
MANAGE_PARAMETRES_BASSIN_ROLES: frozenset[RoleMembre] = frozenset(
    {RoleMembre.PROPRIETAIRE, RoleMembre.GESTIONNAIRE}
)
MANAGE_ALERTE_ROLES: frozenset[RoleMembre] = frozenset(
    {
        RoleMembre.PROPRIETAIRE,
        RoleMembre.GESTIONNAIRE,
        RoleMembre.TECHNICIEN,  # legacy
    }
)
MANAGE_NOURRISSAGE_ROLES: frozenset[RoleMembre] = frozenset(
    {
        RoleMembre.PROPRIETAIRE,
        RoleMembre.GESTIONNAIRE,
        RoleMembre.TECHNICIEN,
    }
)
READ_ROLES: frozenset[RoleMembre] = frozenset(RoleMembre)


class AuthorizationService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    def require_technicien_plateforme(self, user: Utilisateur) -> Utilisateur:
        if user.role_plateforme != RolePlateforme.TECHNICIEN_AQUASILURE:
            raise ForbiddenError(
                "Accès réservé aux techniciens AquaSilure",
                code="technician_only",
            )
        return user

    def is_technicien_plateforme(self, user: Utilisateur) -> bool:
        return user.role_plateforme == RolePlateforme.TECHNICIEN_AQUASILURE

    async def get_membership(
        self,
        id_exploitation: int,
        id_utilisateur: int,
        *,
        require_active: bool = True,
    ) -> Optional[MembreExploitation]:
        result = await self.session.execute(
            select(MembreExploitation).where(
                MembreExploitation.id_exploitation == id_exploitation,
                MembreExploitation.id_utilisateur == id_utilisateur,
            )
        )
        membership = result.scalar_one_or_none()
        if membership is None:
            return None
        if require_active and not membership.est_actif:
            return None
        return membership

    async def _ensure_exploitation_exists(self, id_exploitation: int) -> Exploitation:
        exp = await self.session.get(Exploitation, id_exploitation)
        if exp is None:
            raise NotFoundError("Exploitation introuvable")
        return exp

    async def require_membership(
        self,
        user: Utilisateur,
        id_exploitation: int,
        *,
        require_active: bool = True,
    ) -> MembreExploitation:
        await self._ensure_exploitation_exists(id_exploitation)

        # Support lecture : technicien plateforme
        if self.is_technicien_plateforme(user):
            phantom = MembreExploitation(
                id_exploitation=id_exploitation,
                id_utilisateur=user.id_utilisateur,
                role=RoleMembre.OBSERVATEUR,
                est_actif=True,
            )
            return phantom

        result = await self.session.execute(
            select(MembreExploitation).where(
                MembreExploitation.id_exploitation == id_exploitation,
                MembreExploitation.id_utilisateur == user.id_utilisateur,
            )
        )
        membership = result.scalar_one_or_none()
        if membership is None:
            raise CrossExploitationAccessError(
                "Vous n'êtes pas membre de cette exploitation."
            )
        if require_active and not membership.est_actif:
            raise InactiveMemberError()
        return membership

    async def require_roles(
        self,
        user: Utilisateur,
        id_exploitation: int,
        allowed: Sequence[RoleMembre] | frozenset[RoleMembre],
        *,
        require_active: bool = True,
        allow_tech_read: bool = False,
    ) -> MembreExploitation:
        allowed_set = frozenset(allowed)
        is_read_only = allowed_set <= READ_ROLES and allowed_set == READ_ROLES

        if self.is_technicien_plateforme(user):
            if allow_tech_read or is_read_only:
                return await self.require_membership(user, id_exploitation)
            raise ForbiddenError(
                "Opération métier réservée aux membres de l'exploitation. "
                "Utilisez l'API technicien pour la maintenance matérielle."
            )

        membership = await self.require_membership(
            user, id_exploitation, require_active=require_active
        )
        if membership.role not in allowed_set:
            raise ForbiddenError(
                f"Rôle insuffisant (requis: {', '.join(sorted(r.value for r in allowed_set))})"
            )
        return membership

    async def can_manage_users(
        self, user: Utilisateur, id_exploitation: int
    ) -> MembreExploitation:
        try:
            return await self.require_roles(user, id_exploitation, MANAGE_USERS_ROLES)
        except ForbiddenError as exc:
            raise UnauthorizedMemberError() from exc

    async def can_manage_exploitation(
        self, user: Utilisateur, id_exploitation: int
    ) -> MembreExploitation:
        return await self.require_roles(user, id_exploitation, MANAGE_EXPLOITATION_ROLES)

    async def can_manage_bassin(
        self, user: Utilisateur, id_exploitation: int
    ) -> MembreExploitation:
        return await self.require_roles(user, id_exploitation, MANAGE_BASSIN_ROLES)

    async def can_manage_parametres_bassin(
        self, user: Utilisateur, id_exploitation: int
    ) -> MembreExploitation:
        return await self.require_roles(
            user, id_exploitation, MANAGE_PARAMETRES_BASSIN_ROLES
        )

    async def can_manage_alerte(
        self, user: Utilisateur, id_exploitation: int
    ) -> MembreExploitation:
        return await self.require_roles(user, id_exploitation, MANAGE_ALERTE_ROLES)

    async def can_manage_nourrissage(
        self, user: Utilisateur, id_exploitation: int
    ) -> MembreExploitation:
        return await self.require_roles(user, id_exploitation, MANAGE_NOURRISSAGE_ROLES)

    async def can_read(
        self, user: Utilisateur, id_exploitation: int
    ) -> MembreExploitation:
        return await self.require_roles(
            user, id_exploitation, READ_ROLES, allow_tech_read=True
        )

    async def can_manage_station(
        self, user: Utilisateur, id_exploitation: int
    ) -> MembreExploitation:
        """Appairage (code activation) — propriétaire / gestionnaire."""
        return await self.can_manage_bassin(user, id_exploitation)

    async def can_manage_capteur(
        self, user: Utilisateur, id_exploitation: int
    ) -> MembreExploitation:
        raise ForbiddenError(
            "La configuration des capteurs est réservée aux techniciens AquaSilure "
            "et à l'auto-enregistrement IoT."
        )

    async def can_manage_seuil(
        self, user: Utilisateur, id_exploitation: int
    ) -> MembreExploitation:
        return await self.can_manage_parametres_bassin(user, id_exploitation)

    async def can_manage_analysis(
        self, user: Utilisateur, id_exploitation: int
    ) -> MembreExploitation:
        return await self.can_read(user, id_exploitation)

    async def count_active_owners(self, id_exploitation: int) -> int:
        result = await self.session.execute(
            select(func.count())
            .select_from(MembreExploitation)
            .where(
                MembreExploitation.id_exploitation == id_exploitation,
                MembreExploitation.role == RoleMembre.PROPRIETAIRE,
                MembreExploitation.est_actif.is_(True),
            )
        )
        return int(result.scalar_one())
