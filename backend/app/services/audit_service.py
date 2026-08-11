"""Audit trail writer for sensitive membership / security actions."""

from __future__ import annotations

import json
from typing import Any, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.journal_audit import JournalAudit
from app.utils.logging import get_logger

logger = get_logger("audit")


def _serialize(value: Any) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, str):
        return value
    try:
        return json.dumps(value, ensure_ascii=False, default=str)
    except TypeError:
        return str(value)


class AuditService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def log(
        self,
        *,
        action: str,
        entite: str,
        id_exploitation: Optional[int] = None,
        id_acteur: Optional[int] = None,
        id_cible: Optional[int] = None,
        ancienne_valeur: Any = None,
        nouvelle_valeur: Any = None,
        ip_adresse: Optional[str] = None,
        detail: Optional[str] = None,
    ) -> JournalAudit:
        entry = JournalAudit(
            id_exploitation=id_exploitation,
            id_acteur=id_acteur,
            id_cible=id_cible,
            action=action[:80],
            entite=entite[:80],
            ancienne_valeur=_serialize(ancienne_valeur),
            nouvelle_valeur=_serialize(nouvelle_valeur),
            ip_adresse=ip_adresse,
            detail=detail,
        )
        self.session.add(entry)
        await self.session.flush()
        await self.session.refresh(entry)
        logger.info(
            "audit action=%s entite=%s exp=%s acteur=%s cible=%s",
            action,
            entite,
            id_exploitation,
            id_acteur,
            id_cible,
        )
        return entry
