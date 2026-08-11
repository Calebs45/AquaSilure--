"""Calibrations & interventions."""

from typing import Any, Dict, List

from fastapi import APIRouter, status

from app.dependencies.deps import CurrentUser, DbSession
from app.schemas.supervision import CalibrationCreate, InterventionCreate
from app.services.maintenance_service import MaintenanceService

router = APIRouter()


@router.post(
    "/capteurs/{id_capteur}/calibrations",
    status_code=status.HTTP_201_CREATED,
    summary="Enregistrer une calibration (technicien)",
    tags=["Technicien — Maintenance"],
)
async def create_calibration(
    id_capteur: int,
    payload: CalibrationCreate,
    user: CurrentUser,
    db: DbSession,
) -> Dict[str, Any]:
    cal = await MaintenanceService(db).create_calibration(user, id_capteur, payload)
    return {
        "id_calibration": cal.id_calibration,
        "id_capteur": cal.id_capteur,
        "methode": cal.methode,
        "resultat": cal.resultat,
        "date_calibration": cal.date_calibration.isoformat()
        if cal.date_calibration
        else None,
        "date_prochaine": cal.date_prochaine.isoformat() if cal.date_prochaine else None,
    }


@router.get(
    "/capteurs/{id_capteur}/calibrations",
    summary="Historique des calibrations",
    tags=["Technicien — Maintenance"],
)
async def list_calibrations(
    id_capteur: int, user: CurrentUser, db: DbSession
) -> List[Dict[str, Any]]:
    rows = await MaintenanceService(db).list_calibrations(user, id_capteur)
    return [
        {
            "id_calibration": c.id_calibration,
            "methode": c.methode,
            "resultat": c.resultat,
            "notes": c.notes,
            "date_calibration": c.date_calibration.isoformat()
            if c.date_calibration
            else None,
            "date_prochaine": c.date_prochaine.isoformat() if c.date_prochaine else None,
        }
        for c in rows
    ]


@router.post(
    "/interventions",
    status_code=status.HTTP_201_CREATED,
    summary="Déclarer une intervention / maintenance",
    tags=["Métier — Maintenance"],
)
async def create_intervention(
    payload: InterventionCreate, user: CurrentUser, db: DbSession
) -> Dict[str, Any]:
    i = await MaintenanceService(db).create_intervention(user, payload)
    return {
        "id_intervention": i.id_intervention,
        "type_intervention": i.type_intervention,
        "titre": i.titre,
        "date_intervention": i.date_intervention.isoformat()
        if i.date_intervention
        else None,
    }
