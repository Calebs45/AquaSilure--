#!/usr/bin/env python3
"""Seed the provisional Clarias gariepinus biological catalog after v1.4 migration."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from sqlalchemy import select, text

from app.db.database import AsyncSessionLocal, close_db
from app.models.referentiel import Espece, ParametreReference, TypeParametre

SPECIES = {
    "code": "CLARIAS_GARIEPINUS",
    "nom_scientifique": "Clarias gariepinus",
    "nom_commun": "Silure africain",
    "famille": "Clariidae",
    "description": "Référentiel initial AquaSilure — validation scientifique obligatoire avant production.",
    "statut_validation": "PROVISOIRE",
}

# Existing demo thresholds are used only as a provisional starting point.
PARAMETERS = [
    ("TEMP", "Température", "°C", "TEMPERATURE", 20.0, 34.0, 26.0, 28.0, 24.0, 30.0, 20.0, 34.0),
    ("PH", "Potentiel hydrogène", "pH", "PH", 5.5, 9.0, 6.8, 7.5, 6.5, 8.0, 5.5, 9.0),
    ("OXYGEN", "Oxygène dissous", "mg/L", "OXYGENE_DISSOUS", 2.0, 12.0, 5.0, 8.0, 3.0, 8.0, 2.0, 12.0),
    ("TURBIDITY", "Turbidité", "NTU", "TURBIDITE", 0.0, 100.0, 0.0, 35.0, 0.0, 50.0, None, 100.0),
    ("WATER_LEVEL", "Niveau d'eau", "%", "NIVEAU_EAU", 20.0, 100.0, 60.0, 90.0, 40.0, 95.0, 20.0, 100.0),
    ("FEED_LEVEL", "Niveau d'aliment", "%", "NIVEAU_ALIMENT", 5.0, 100.0, 45.0, 100.0, 20.0, 100.0, 5.0, None),
]


async def main() -> None:
    try:
        async with AsyncSessionLocal() as session:
            table_exists = await session.execute(text("SHOW TABLES LIKE 'especes'"))
            if table_exists.scalar_one_or_none() is None:
                print("ERROR: biological reference tables are not installed.")
                print("Run first: alembic upgrade head")
                print("If this existing database was never stamped: alembic stamp 0004_supervision, then alembic upgrade head")
                return

            species = (await session.execute(select(Espece).where(Espece.code == SPECIES["code"]))).scalar_one_or_none()
            if species is None:
                species = Espece(**SPECIES)
                session.add(species)
                await session.flush()

            created_types = created_refs = 0
            for code, label, unit, legacy, minimum, maximum, opt_min, opt_max, warn_min, warn_max, crit_min, crit_max in PARAMETERS:
                param_type = (await session.execute(select(TypeParametre).where(TypeParametre.code == code))).scalar_one_or_none()
                if param_type is None:
                    param_type = TypeParametre(code=code, libelle=label, unite_defaut=unit, code_capteur_legacy=legacy)
                    session.add(param_type)
                    await session.flush()
                    created_types += 1

                existing = (await session.execute(
                    select(ParametreReference).where(
                        ParametreReference.id_espece == species.id_espece,
                        ParametreReference.id_type_parametre == param_type.id_type_parametre,
                        ParametreReference.version == 1,
                    )
                )).scalar_one_or_none()
                if existing is None:
                    session.add(ParametreReference(
                        id_espece=species.id_espece,
                        id_type_parametre=param_type.id_type_parametre,
                        unite=unit,
                        minimum=minimum,
                        maximum=maximum,
                        optimum_min=opt_min,
                        optimum_max=opt_max,
                        avertissement_min=warn_min,
                        avertissement_max=warn_max,
                        critique_min=crit_min,
                        critique_max=crit_max,
                        source="AquaSilure demo baseline — scientific review required",
                        statut_validation="PROVISOIRE",
                        version=1,
                        est_actif=True,
                    ))
                    created_refs += 1

            await session.commit()
            print("=== Biological reference catalog ready ===")
            print(f"Species: {species.nom_scientifique} ({species.statut_validation})")
            print(f"Created types: {created_types}; created references: {created_refs}")
            print("WARNING: all ranges are PROVISOIRE and require aquaculture expert validation.")
    finally:
        await close_db()


if __name__ == "__main__":
    asyncio.run(main())
