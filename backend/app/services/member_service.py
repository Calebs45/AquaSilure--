"""
MemberService — administration des adhésions (MembreExploitation).

Toutes les opérations d'invitation / rôle / activation sont scopées
à une exploitation et réservées au PROPRIETAIRE (via AuthorizationService).
"""

from __future__ import annotations

from typing import List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    ConflictError,
    LastOwnerError,
    NotFoundError,
    SelfActivationError,
    SelfDeactivationError,
)
from app.models.enums import RoleMembre
from app.models.membre_exploitation import MembreExploitation
from app.models.utilisateur import Utilisateur
from app.repositories.exploitation_repo import ExploitationRepository, MembreRepository
from app.repositories.utilisateur_repo import UtilisateurRepository
from app.schemas.exploitation import (
    MembreCreate,
    MembreResponse,
    MembreRoleUpdate,
)
from app.services.audit_service import AuditService
from app.services.authorization_service import AuthorizationService
from app.services.notification_service import NotificationService


class MemberService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.authz = AuthorizationService(session)
        self.membres = MembreRepository(session)
        self.users = UtilisateurRepository(session)
        self.exploitations = ExploitationRepository(session)
        self.audit = AuditService(session)
        self.notifications = NotificationService(session)

    def _to_response(
        self, membership: MembreExploitation, user: Optional[Utilisateur]
    ) -> MembreResponse:
        return MembreResponse(
            id_exploitation=membership.id_exploitation,
            id_utilisateur=membership.id_utilisateur,
            role=membership.role,
            est_actif=membership.est_actif,
            date_adhesion=membership.date_adhesion,
            prenom=user.prenom if user else None,
            nom=user.nom if user else None,
            email=user.email if user else None,
            compte_est_actif=user.est_actif if user else None,
        )

    async def list_members(
        self,
        actor: Utilisateur,
        id_exploitation: int,
        *,
        actifs_only: bool = False,
    ) -> List[MembreResponse]:
        await self.authz.can_read(actor, id_exploitation)
        rows = await self.membres.list_membres(id_exploitation, actifs_only=actifs_only)
        return [self._to_response(m, u) for m, u in rows]

    async def get_member(
        self, actor: Utilisateur, id_exploitation: int, id_utilisateur: int
    ) -> MembreResponse:
        await self.authz.can_read(actor, id_exploitation)
        membership = await self.membres.get_membership(id_exploitation, id_utilisateur)
        if membership is None:
            raise NotFoundError("Membre introuvable dans cette exploitation")
        target = await self.users.get(id_utilisateur)
        return self._to_response(membership, target)

    async def invite_member(
        self,
        actor: Utilisateur,
        id_exploitation: int,
        data: MembreCreate,
        *,
        ip_adresse: Optional[str] = None,
    ) -> MembreResponse:
        await self.authz.can_manage_users(actor, id_exploitation)

        target = await self.users.get_by_email(data.email.lower().strip())
        if target is None:
            raise NotFoundError("Aucun utilisateur avec cet email")
        if not target.est_actif:
            raise ConflictError("Ce compte utilisateur est désactivé au niveau global")

        existing = await self.membres.get_membership(
            id_exploitation, target.id_utilisateur
        )
        if existing is not None:
            if existing.est_actif:
                raise ConflictError("Cet utilisateur est déjà membre actif")
            # Ré-invitation d'un membre inactif : réactive + applique le rôle
            old_role = existing.role.value
            existing.role = data.role
            existing.est_actif = True
            await self.session.flush()
            await self.session.refresh(existing)
            await self.audit.log(
                action="MEMBER_REINVITE",
                entite="MembreExploitation",
                id_exploitation=id_exploitation,
                id_acteur=actor.id_utilisateur,
                id_cible=target.id_utilisateur,
                ancienne_valeur={"role": old_role, "est_actif": False},
                nouvelle_valeur={"role": existing.role.value, "est_actif": True},
                ip_adresse=ip_adresse,
            )
            await self.notifications.notify(
                id_utilisateur=target.id_utilisateur,
                id_exploitation=id_exploitation,
                type_notification="MEMBER_REINVITED",
                titre="Réactivation dans une exploitation",
                message=(
                    f"Votre adhésion a été réactivée avec le rôle {existing.role.value}."
                ),
            )
            return self._to_response(existing, target)

        from datetime import datetime, timezone

        membership = MembreExploitation(
            id_exploitation=id_exploitation,
            id_utilisateur=target.id_utilisateur,
            role=data.role,
            est_actif=True,
            date_adhesion=datetime.now(timezone.utc).replace(tzinfo=None),
        )
        membership = await self.membres.add(membership)

        await self.audit.log(
            action="MEMBER_INVITE",
            entite="MembreExploitation",
            id_exploitation=id_exploitation,
            id_acteur=actor.id_utilisateur,
            id_cible=target.id_utilisateur,
            ancienne_valeur=None,
            nouvelle_valeur={"role": membership.role.value, "est_actif": True},
            ip_adresse=ip_adresse,
        )
        await self.notifications.notify(
            id_utilisateur=target.id_utilisateur,
            id_exploitation=id_exploitation,
            type_notification="MEMBER_INVITED",
            titre="Invitation à une exploitation",
            message=(
                f"Vous avez été ajouté(e) avec le rôle {membership.role.value}."
            ),
        )
        return self._to_response(membership, target)

    async def change_role(
        self,
        actor: Utilisateur,
        id_exploitation: int,
        id_utilisateur: int,
        data: MembreRoleUpdate,
        *,
        ip_adresse: Optional[str] = None,
    ) -> MembreResponse:
        await self.authz.can_manage_users(actor, id_exploitation)

        membership = await self.membres.get_membership(id_exploitation, id_utilisateur)
        if membership is None:
            raise NotFoundError("Membre introuvable dans cette exploitation")

        old_role = membership.role
        new_role = data.role

        if old_role == new_role:
            target = await self.users.get(id_utilisateur)
            return self._to_response(membership, target)

        # Downgrading / removing the last active owner is forbidden
        if (
            old_role == RoleMembre.PROPRIETAIRE
            and new_role != RoleMembre.PROPRIETAIRE
            and membership.est_actif
        ):
            owners = await self.authz.count_active_owners(id_exploitation)
            if owners <= 1:
                raise LastOwnerError(
                    "Impossible de retirer le rôle PROPRIETAIRE du dernier propriétaire actif."
                )

        membership.role = new_role
        await self.session.flush()
        await self.session.refresh(membership)

        target = await self.users.get(id_utilisateur)
        await self.audit.log(
            action="MEMBER_ROLE_CHANGE",
            entite="MembreExploitation",
            id_exploitation=id_exploitation,
            id_acteur=actor.id_utilisateur,
            id_cible=id_utilisateur,
            ancienne_valeur={"role": old_role.value},
            nouvelle_valeur={"role": new_role.value},
            ip_adresse=ip_adresse,
        )
        if target is not None:
            await self.notifications.notify(
                id_utilisateur=target.id_utilisateur,
                id_exploitation=id_exploitation,
                type_notification="MEMBER_ROLE_CHANGED",
                titre="Changement de rôle",
                message=(
                    f"Votre rôle est passé de {old_role.value} à {new_role.value}."
                ),
            )
        return self._to_response(membership, target)

    async def activate_member(
        self,
        actor: Utilisateur,
        id_exploitation: int,
        id_utilisateur: int,
        *,
        ip_adresse: Optional[str] = None,
    ) -> MembreResponse:
        await self.authz.can_manage_users(actor, id_exploitation)

        if id_utilisateur == actor.id_utilisateur:
            raise SelfActivationError()

        membership = await self.membres.get_membership(id_exploitation, id_utilisateur)
        if membership is None:
            raise NotFoundError("Membre introuvable dans cette exploitation")

        if membership.est_actif:
            target = await self.users.get(id_utilisateur)
            return self._to_response(membership, target)

        membership.est_actif = True
        await self.session.flush()
        await self.session.refresh(membership)

        target = await self.users.get(id_utilisateur)
        await self.audit.log(
            action="MEMBER_ACTIVATE",
            entite="MembreExploitation",
            id_exploitation=id_exploitation,
            id_acteur=actor.id_utilisateur,
            id_cible=id_utilisateur,
            ancienne_valeur={"est_actif": False},
            nouvelle_valeur={"est_actif": True},
            ip_adresse=ip_adresse,
        )
        if target is not None:
            await self.notifications.notify(
                id_utilisateur=target.id_utilisateur,
                id_exploitation=id_exploitation,
                type_notification="MEMBER_ACTIVATED",
                titre="Adhésion réactivée",
                message="Votre adhésion à l'exploitation a été réactivée.",
            )
        return self._to_response(membership, target)

    async def deactivate_member(
        self,
        actor: Utilisateur,
        id_exploitation: int,
        id_utilisateur: int,
        *,
        ip_adresse: Optional[str] = None,
    ) -> MembreResponse:
        await self.authz.can_manage_users(actor, id_exploitation)

        if id_utilisateur == actor.id_utilisateur:
            raise SelfDeactivationError(
                "Vous ne pouvez pas désactiver votre propre compte."
            )

        membership = await self.membres.get_membership(id_exploitation, id_utilisateur)
        if membership is None:
            raise NotFoundError("Membre introuvable dans cette exploitation")

        if not membership.est_actif:
            target = await self.users.get(id_utilisateur)
            return self._to_response(membership, target)

        if membership.role == RoleMembre.PROPRIETAIRE:
            owners = await self.authz.count_active_owners(id_exploitation)
            if owners <= 1:
                raise LastOwnerError()

        membership.est_actif = False
        await self.session.flush()
        await self.session.refresh(membership)

        target = await self.users.get(id_utilisateur)
        await self.audit.log(
            action="MEMBER_DEACTIVATE",
            entite="MembreExploitation",
            id_exploitation=id_exploitation,
            id_acteur=actor.id_utilisateur,
            id_cible=id_utilisateur,
            ancienne_valeur={"est_actif": True},
            nouvelle_valeur={"est_actif": False},
            ip_adresse=ip_adresse,
        )
        if target is not None:
            await self.notifications.notify(
                id_utilisateur=target.id_utilisateur,
                id_exploitation=id_exploitation,
                type_notification="MEMBER_DEACTIVATED",
                titre="Adhésion désactivée",
                message="Votre adhésion à l'exploitation a été désactivée.",
            )
        return self._to_response(membership, target)

    async def remove_member(
        self,
        actor: Utilisateur,
        id_exploitation: int,
        id_utilisateur: int,
        *,
        ip_adresse: Optional[str] = None,
    ) -> None:
        await self.authz.can_manage_users(actor, id_exploitation)

        if id_utilisateur == actor.id_utilisateur:
            raise SelfDeactivationError(
                "Vous ne pouvez pas vous retirer vous-même de l'exploitation."
            )

        membership = await self.membres.get_membership(id_exploitation, id_utilisateur)
        if membership is None:
            raise NotFoundError("Membre introuvable dans cette exploitation")

        if membership.role == RoleMembre.PROPRIETAIRE and membership.est_actif:
            owners = await self.authz.count_active_owners(id_exploitation)
            if owners <= 1:
                raise LastOwnerError(
                    "Impossible de retirer le dernier propriétaire actif."
                )

        old = {"role": membership.role.value, "est_actif": membership.est_actif}
        await self.membres.delete(membership)

        await self.audit.log(
            action="MEMBER_REMOVE",
            entite="MembreExploitation",
            id_exploitation=id_exploitation,
            id_acteur=actor.id_utilisateur,
            id_cible=id_utilisateur,
            ancienne_valeur=old,
            nouvelle_valeur=None,
            ip_adresse=ip_adresse,
        )
        await self.notifications.notify(
            id_utilisateur=id_utilisateur,
            id_exploitation=id_exploitation,
            type_notification="MEMBER_REMOVED",
            titre="Retrait d'une exploitation",
            message="Vous avez été retiré(e) de l'exploitation.",
        )
