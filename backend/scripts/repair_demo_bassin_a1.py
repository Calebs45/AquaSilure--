#!/usr/bin/env python3
"""Repair/align the demo Bassin A1 as a configured and installed reference model.

Usage:
    cd backend
    python -m scripts.repair_demo_bassin_a1

Requires migrations through 0008_station_installation and the biological seed.
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from sqlalchemy import select, text

from app.db.database import AsyncSessionLocal, close_db
from app.models.bassin import Bassin
from app.models.enums import RolePlateforme, StatutStation
from app.models.referentiel import ConfigurationBassin, Espece
from app.models.station import Station
from app.models.utilisateur import Utilisateur
from app.schemas.referentiel import ConfigurationGenerateRequest
from app.services.referentiel_service import BasinConfigurationService

DEMO_STATION = "ESP32-DEMO-001"


async def main() -> None:
    try:
        async with AsyncSessionLocal() as session:
            required = ("especes", "configurations_bassin")
            for name in required:
                exists = await session.execute(text(f"SHOW TABLES LIKE '{name}'"))
                if exists.scalar_one_or_none() is None:
                    print(f"ERROR: table '{name}' is missing.")
                    print("Run: alembic upgrade head")
                    return

            station = (await session.execute(
                select(Station).where(Station.identifiant_station == DEMO_STATION)
            )).scalar_one_or_none()
            if station is None:
                print(f"ERROR: demo station {DEMO_STATION} not found.")
                print("Run: python -m scripts.seed_demo")
                return

            bassin = await session.get(Bassin, station.id_bassin)
            if bassin is None:
                print("ERROR: demo basin not found.")
                return

            user = (await session.execute(
                select(Utilisateur)
                .where(Utilisateur.role_plateforme == RolePlateforme.CLIENT, Utilisateur.est_actif.is_(True))
                .order_by(Utilisateur.id_utilisateur)
                .limit(1)
            )).scalar_one_or_none()
            if user is None:
                print("ERROR: no active client owner account found.")
                print("Run: python -m scripts.seed_demo")
                return

            species = (await session.execute(
                select(Espece).where(Espece.code == "CLARIAS_GARIEPINUS")
            )).scalar_one_or_none()
            if species is None:
                print("ERROR: Clarias reference not found.")
                print("Run: python -m scripts.seed_biological_reference")
                return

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
                        motif="Réparation du modèle de démonstration Bassin A1",
                    ),
                )
                validated = await service.validate(
                    user,
                    bassin.id_bassin,
                    draft.id_configuration_bassin,
                    "Validation automatique du modèle de démonstration",
                )
                active = await service.activate(
                    user,
                    bassin.id_bassin,
                    validated.id_configuration_bassin,
                    "Activation du modèle de démonstration",
                )

            station.statut = StatutStation.EN_LIGNE
            bassin.statut_operationnel = "ONLINE"
            await session.commit()

            print("=== Bassin A1 repaired ===")
            print(f"Bassin      : {bassin.nom}")
            print(f"Station     : {station.identifiant_station}")
            print(f"Configuration active : v{active.version}")
            print(f"Statut opérationnel : {bassin.statut_operationnel}")
            print(f"Station status       : {station.statut.value}")
    finally:
        await close_db()


if __name__ == "__main__":
    asyncio.run(main())
