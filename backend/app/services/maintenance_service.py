"""Calibrations & interventions (techniciens + lecture métier)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.models.bassin import Bassin
from app.models.calibration_capteur import CalibrationCapteur
from app.models.capteur import Capteur
from app.models.enums import NiveauJournal
from app.models.evenement import Evenement
from app.models.intervention import InterventionMaintenance
from app.models.station import Station
from app.models.utilisateur import Utilisateur
from app.schemas.supervision import CalibrationCreate, InterventionCreate
from app.services.authorization_service import AuthorizationService


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class MaintenanceService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.authz = AuthorizationService(session)

    async def create_calibration(
        self, user: Utilisateur, id_capteur: int, data: CalibrationCreate
    ) -> CalibrationCapteur:
        self.authz.require_technicien_plateforme(user)
        cap = await self.session.get(Capteur, id_capteur)
        if cap is None:
            raise NotFoundError("Capteur introuvable")

        cal = CalibrationCapteur(
            id_capteur=id_capteur,
            id_utilisateur=user.id_utilisateur,
            methode=data.methode,
            resultat=data.resultat or "OK",
            notes=data.notes,
            date_calibration=_now(),
            date_prochaine=data.date_prochaine,
        )
        self.session.add(cal)
        cap.date_calibrage = cal.date_calibration
        if data.date_prochaine is not None:
            cap.date_prochaine_calibration = data.date_prochaine
        await self.session.flush()

        station = await self.session.get(Station, cap.id_station)
        self.session.add(
            Evenement(
                id_bassin=station.id_bassin if station else None,
                id_station=cap.id_station,
                id_capteur=id_capteur,
                type_evenement="CALIBRATION",
                niveau=NiveauJournal.INFO,
                titre=f"Calibration {cap.code_capteur}",
                message=data.notes or data.methode or "Calibration enregistrée",
            )
        )
        await self.session.flush()
        await self.session.refresh(cal)
        return cal

    async def list_calibrations(
        self, user: Utilisateur, id_capteur: int
    ) -> List[CalibrationCapteur]:
        cap = await self.session.get(Capteur, id_capteur)
        if cap is None:
            raise NotFoundError("Capteur introuvable")
        station = await self.session.get(Station, cap.id_station)
        if station is None:
            raise NotFoundError("Station introuvable")
        bassin = await self.session.get(Bassin, station.id_bassin)
        if bassin is None:
            raise NotFoundError("Bassin introuvable")
        await self.authz.can_read(user, bassin.id_exploitation)
        result = await self.session.execute(
            select(CalibrationCapteur)
            .where(CalibrationCapteur.id_capteur == id_capteur)
            .order_by(CalibrationCapteur.date_calibration.desc())
            .limit(50)
        )
        return list(result.scalars().all())

    async def create_intervention(
        self, user: Utilisateur, data: InterventionCreate
    ) -> InterventionMaintenance:
        # Tech plateforme OU propriétaire/gestionnaire déclarant une intervention terrain
        if not self.authz.is_technicien_plateforme(user):
            if data.id_exploitation is None and data.id_bassin is None:
                raise NotFoundError("id_exploitation ou id_bassin requis")
            id_exp = data.id_exploitation
            if id_exp is None and data.id_bassin is not None:
                b = await self.session.get(Bassin, data.id_bassin)
                if b is None:
                    raise NotFoundError("Bassin introuvable")
                id_exp = b.id_exploitation
            await self.authz.can_manage_alerte(user, id_exp)  # type: ignore[arg-type]

        interv = InterventionMaintenance(
            id_exploitation=data.id_exploitation,
            id_bassin=data.id_bassin,
            id_station=data.id_station,
            id_capteur=data.id_capteur,
            id_utilisateur=user.id_utilisateur,
            type_intervention=data.type_intervention[:80],
            titre=data.titre[:150],
            compte_rendu=data.compte_rendu,
            pieces_remplacees=data.pieces_remplacees,
            date_intervention=_now(),
        )
        self.session.add(interv)
        await self.session.flush()

        if data.id_station is not None:
            st = await self.session.get(Station, data.id_station)
            if st is not None:
                st.date_derniere_maintenance = interv.date_intervention

        self.session.add(
            Evenement(
                id_exploitation=data.id_exploitation,
                id_bassin=data.id_bassin,
                id_station=data.id_station,
                id_capteur=data.id_capteur,
                type_evenement="MAINTENANCE",
                niveau=NiveauJournal.INFO,
                titre=data.titre[:150],
                message=data.compte_rendu,
            )
        )
        await self.session.flush()
        await self.session.refresh(interv)
        return interv
