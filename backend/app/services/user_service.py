"""UserService — profil utilisateur uniquement (pas d'administration de droits)."""

from __future__ import annotations

from typing import List, Optional, Sequence

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError, ValidationAppError
from app.models.utilisateur import Utilisateur
from app.repositories.utilisateur_repo import UtilisateurRepository
from app.schemas.auth import PasswordChangeRequest, UserPublicResponse, UserUpdateRequest
from app.security.security import hash_password, verify_password


class UserService:
    """Gestion du compte / profil. Les droits métier sont dans MemberService."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repo = UtilisateurRepository(session)

    async def get(self, id_utilisateur: int) -> Utilisateur:
        user = await self.repo.get(id_utilisateur)
        if user is None:
            raise NotFoundError("Utilisateur introuvable")
        return user

    async def get_by_email(self, email: str) -> Optional[Utilisateur]:
        return await self.repo.get_by_email(email)

    async def update_profile(self, user: Utilisateur, data: UserUpdateRequest) -> Utilisateur:
        if data.prenom is not None:
            user.prenom = data.prenom.strip()
        if data.nom is not None:
            user.nom = data.nom.strip()
        await self.session.flush()
        await self.session.refresh(user)
        return user

    async def change_password(self, user: Utilisateur, data: PasswordChangeRequest) -> None:
        if not verify_password(data.mot_de_passe_actuel, user.mot_de_passe_hash):
            raise ValidationAppError("Mot de passe actuel incorrect")
        user.mot_de_passe_hash = hash_password(data.nouveau_mot_de_passe)
        await self.session.flush()

    async def search(
        self,
        *,
        q: str,
        limit: int = 20,
    ) -> List[UserPublicResponse]:
        """Recherche légère pour invitation de membres (email / nom / prénom)."""
        needle = q.strip().lower()
        if len(needle) < 2:
            return []
        term = f"%{needle}%"
        # MySQL-compatible case-insensitive match (no ILIKE)
        stmt = (
            select(Utilisateur)
            .where(
                Utilisateur.est_actif.is_(True),
                or_(
                    func.lower(Utilisateur.email).like(term),
                    func.lower(Utilisateur.nom).like(term),
                    func.lower(Utilisateur.prenom).like(term),
                ),
            )
            .order_by(Utilisateur.nom, Utilisateur.prenom)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        users = result.scalars().all()
        return [
            UserPublicResponse(
                id_utilisateur=u.id_utilisateur,
                prenom=u.prenom,
                nom=u.nom,
                email=u.email,
            )
            for u in users
        ]
