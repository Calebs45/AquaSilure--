#!/usr/bin/env python3
"""
Seed minimal demo data (requires a running MySQL with schema applied).

Usage:
  cd backend
  python -m scripts.seed_demo
"""

from __future__ import annotations

import asyncio
import math
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from sqlalchemy import func, select

from app.db.database import AsyncSessionLocal, close_db
from app.models.bassin import Bassin
from app.models.capteur import Capteur
from app.models.enums import (
    RoleMembre,
    RolePlateforme,
    StatutBassin,
    StatutCapteur,
    StatutStation,
    TypeCapteur,
)
from app.models.exploitation import Exploitation
from app.models.membre_exploitation import MembreExploitation
from app.models.seuil import Seuil
from app.models.referentiel import Espece
from app.models.station import Station
from app.models.utilisateur import Utilisateur
from app.schemas.iot import LotIngestRequest, MesureIngestItem
from app.schemas.referentiel import ConfigurationGenerateRequest
from app.security.security import generate_api_key, hash_api_key, hash_password
from app.services.iot_service import IoTService
from app.services.referentiel_service import BasinConfigurationService

DEMO_ADMIN_EMAIL = "admin@aquasilure.cm"
DEMO_TECH_EMAIL = "tech@aquasilure.cm"
# `.local` is rejected by standard email validators in browser/API workflows.
# It is kept only to upgrade old demo databases automatically.
LEGACY_DEMO_ADMIN_EMAIL = "admin@aquasilure.local"
LEGACY_DEMO_TECH_EMAIL = "tech@aquasilure.local"


async def _seed_telemetry(session, station: Station, *, hours: int = 24) -> None:
    """Create a compact but realistic telemetry history for the demo workspace."""
    service = IoTService(session)
    now = datetime.now(timezone.utc).replace(tzinfo=None)

    for index in range(hours):
        measured_at = now - timedelta(hours=hours - 1 - index)
        wave = math.sin(index / 3.2)
        oxygen = 5.1 + 0.35 * math.sin(index / 2.5)
        # The latest two batches intentionally approach the oxygen threshold so the
        # dashboard has a meaningful alert/recommendation workflow to demonstrate.
        if index == hours - 2:
            oxygen = 3.15
        elif index == hours - 1:
            oxygen = 2.45

        payload = LotIngestRequest(
            identifiant_lot=f"DEMO-{measured_at.strftime('%Y%m%d%H')}-{index:02d}",
            date_mesure=measured_at,
            mesures=[
                MesureIngestItem(code_capteur="TEMP-01", valeur=26.8 + 0.45 * wave),
                MesureIngestItem(code_capteur="PH-01", valeur=7.15 + 0.12 * math.sin(index / 4.0)),
                MesureIngestItem(code_capteur="TURB-01", valeur=24 + 4.5 * math.sin(index / 5.0)),
                MesureIngestItem(code_capteur="DO-01", valeur=oxygen),
                MesureIngestItem(code_capteur="NIV-01", valeur=82 + 3.5 * math.sin(index / 4.5)),
                MesureIngestItem(code_capteur="FEED-01", valeur=max(18, 76 - index * 1.4)),
            ],
        )
        await service.ingest_lot(station, payload)


async def _ensure_demo_basin_online(session, user: Utilisateur, station: Station) -> None:
    """Make the demo basin a complete installed reference when v1.4 catalog exists."""
    bassin = await session.get(Bassin, station.id_bassin)
    if bassin is None:
        return
    species = (await session.execute(
        select(Espece).where(Espece.code == "CLARIAS_GARIEPINUS")
    )).scalar_one_or_none()
    if species is None:
        print("Biological catalog missing: demo basin remains without configuration. Run seed_biological_reference.")
        return

    from app.models.referentiel import ConfigurationBassin

    active = (await session.execute(
        select(ConfigurationBassin).where(
            ConfigurationBassin.id_bassin == bassin.id_bassin,
            ConfigurationBassin.est_active.is_(True),
        )
    )).scalar_one_or_none()
    if active is None:
        service = BasinConfigurationService(session)
        draft = await service.generate(
            user,
            bassin.id_bassin,
            ConfigurationGenerateRequest(
                id_espece=species.id_espece,
                motif="Configuration initiale du bassin démonstration",
            ),
        )
        validated = await service.validate(
            user,
            bassin.id_bassin,
            draft.id_configuration_bassin,
            "Validation automatique pour le scénario de démonstration",
        )
        await service.activate(
            user,
            bassin.id_bassin,
            validated.id_configuration_bassin,
            "Installation démonstration terminée",
        )

    bassin.statut_operationnel = "ONLINE"


async def _run_seed() -> None:
    async with AsyncSessionLocal() as session:
        existing_new = await session.execute(
            select(Utilisateur).where(Utilisateur.email == DEMO_ADMIN_EMAIL)
        )
        existing_legacy = await session.execute(
            select(Utilisateur).where(Utilisateur.email == LEGACY_DEMO_ADMIN_EMAIL)
        )
        demo_user = existing_new.scalar_one_or_none() or existing_legacy.scalar_one_or_none()
        if demo_user is not None:
            # Upgrade the original `.local` demo address so it can pass Pydantic/EmailStr validation.
            if demo_user.email == LEGACY_DEMO_ADMIN_EMAIL:
                demo_user.email = DEMO_ADMIN_EMAIL
                await session.flush()
                print(f"Legacy demo login upgraded to {DEMO_ADMIN_EMAIL}")

            existing_tech = await session.execute(
                select(Utilisateur).where(Utilisateur.email == DEMO_TECH_EMAIL)
            )
            legacy_tech = await session.execute(
                select(Utilisateur).where(Utilisateur.email == LEGACY_DEMO_TECH_EMAIL)
            )
            tech_user = existing_tech.scalar_one_or_none() or legacy_tech.scalar_one_or_none()
            if tech_user is not None and tech_user.email == LEGACY_DEMO_TECH_EMAIL:
                tech_user.email = DEMO_TECH_EMAIL
                await session.flush()
                print(f"Legacy technician login upgraded to {DEMO_TECH_EMAIL}")

            station_result = await session.execute(
                select(Station).where(Station.identifiant_station == "ESP32-DEMO-001")
            )
            station = station_result.scalar_one_or_none()
            if station is None:
                print("Demo user exists but demo station is missing. Reset the demo database or add the station.")
                return

            from app.models.lot_acquisition import LotAcquisition

            lot_count_result = await session.execute(
                select(func.count())
                .select_from(LotAcquisition)
                .where(LotAcquisition.id_station == station.id_station)
            )
            lot_count = int(lot_count_result.scalar_one())
            if lot_count < 24:
                await _seed_telemetry(session, station)
                print("=== Demo telemetry added ===")
                print("24 hourly batches, analyses, alert and recommendation are now available.")
            else:
                print(f"Demo data and telemetry already present ({lot_count} batches).")
            await _ensure_demo_basin_online(session, demo_user, station)
            await session.commit()
            print("Demo basin is configured and ONLINE as the installed reference model.")
            return

        user = Utilisateur(
            prenom="Admin",
            nom="Aquasilure",
            email=DEMO_ADMIN_EMAIL,
            mot_de_passe_hash=hash_password("Admin123!"),
            est_actif=True,
            role_plateforme=RolePlateforme.CLIENT,
        )
        session.add(user)
        await session.flush()

        tech = Utilisateur(
            prenom="Tech",
            nom="AquaSilure",
            email=DEMO_TECH_EMAIL,
            mot_de_passe_hash=hash_password("Tech1234!"),
            est_actif=True,
            role_plateforme=RolePlateforme.TECHNICIEN_AQUASILURE,
        )
        session.add(tech)
        await session.flush()

        exp = Exploitation(
            nom="Ferme Pilote Yaoundé",
            localisation="Yaoundé, Cameroun",
            description="Exploitation de démonstration AquaSilure",
        )
        session.add(exp)
        await session.flush()

        session.add(
            MembreExploitation(
                id_exploitation=exp.id_exploitation,
                id_utilisateur=user.id_utilisateur,
                role=RoleMembre.PROPRIETAIRE,
                est_actif=True,
            )
        )

        bassin = Bassin(
            id_exploitation=exp.id_exploitation,
            nom="Bassin A1",
            espece="Clarias gariepinus",
            volume_m3=50,
            profondeur_m=1.5,
            statut=StatutBassin.ACTIF,
        )
        session.add(bassin)
        await session.flush()

        plain_key = generate_api_key()
        station = Station(
            id_bassin=bassin.id_bassin,
            identifiant_station="ESP32-DEMO-001",
            nom="Station Demo A1",
            cle_api_hash=hash_api_key(plain_key),
            version_firmware="1.0.0",
            statut=StatutStation.HORS_LIGNE,
            date_installation=date.today(),
        )
        session.add(station)
        await session.flush()

        sensors = [
            ("TEMP-01", TypeCapteur.TEMPERATURE, "°C", "GPIO32"),
            ("PH-01", TypeCapteur.PH, "pH", "GPIO33"),
            ("TURB-01", TypeCapteur.TURBIDITE, "NTU", "GPIO34"),
            ("DO-01", TypeCapteur.OXYGENE_DISSOUS, "mg/L", "GPIO35"),
            ("NIV-01", TypeCapteur.NIVEAU_EAU, "%", "GPIO36"),
            ("FEED-01", TypeCapteur.NIVEAU_ALIMENT, "%", "GPIO39"),
        ]
        for code, t, unit, gpio in sensors:
            session.add(
                Capteur(
                    id_station=station.id_station,
                    code_capteur=code,
                    type_capteur=t,
                    unite=unit,
                    gpio=gpio,
                    statut=StatutCapteur.ACTIF,
                    modele="Demo",
                )
            )

        thresholds = [
            (TypeCapteur.TEMPERATURE, 24, 30, 20, 34, "°C"),
            (TypeCapteur.PH, 6.5, 8.0, 5.5, 9.0, "pH"),
            (TypeCapteur.TURBIDITE, 0, 50, None, 100, "NTU"),
            (TypeCapteur.OXYGENE_DISSOUS, 3.0, 8.0, 2.0, 12.0, "mg/L"),
            (TypeCapteur.NIVEAU_EAU, 40, 95, 20, 100, "%"),
            (TypeCapteur.NIVEAU_ALIMENT, 20, 100, 5, None, "%"),
        ]
        for t, amin, amax, cmin, cmax, unit in thresholds:
            session.add(
                Seuil(
                    id_bassin=bassin.id_bassin,
                    type_parametre=t,
                    avertissement_min=amin,
                    avertissement_max=amax,
                    critique_min=cmin,
                    critique_max=cmax,
                    unite=unit,
                    est_actif=True,
                )
            )

        # The ingestion service also creates analyses, recommendations, alerts and
        # timeline events; this keeps the demonstration data aligned with production.
        await session.flush()
        await _seed_telemetry(session, station)
        await _ensure_demo_basin_online(session, user, station)
        await session.commit()

        print("=== Demo seed OK ===")
        print(f"Client : {DEMO_ADMIN_EMAIL} / Admin123!  (PROPRIETAIRE)")
        print(f"Tech   : {DEMO_TECH_EMAIL} / Tech1234!   (TECHNICIEN_AQUASILURE)")
        print("Station: ESP32-DEMO-001")
        print(f"API key: {plain_key}")
        print("Save the API key now — only the hash is stored.")
        print("Appairage neuf: POST /invitations-station puis POST /iot/register")


async def main() -> None:
    """Run the seed and always dispose the async engine before the event loop closes."""
    try:
        await _run_seed()
    finally:
        await close_db()


if __name__ == "__main__":
    asyncio.run(main())
