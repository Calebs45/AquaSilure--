"""supervision v1.3 — sites, enrichissements, calibrations, events

Revision ID: 0004_supervision
Revises: 0003_arch_v12
Create Date: 2026-08-03

Prefer sql/aquasilure_extension_supervision_v1_3.sql for full MySQL DDL.
This revision is a lightweight stamp-compatible note + best-effort adds.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0004_supervision"
down_revision: Union[str, None] = "0003_arch_v12"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    tables = inspector.get_table_names()

    if "sites" not in tables:
        op.create_table(
            "sites",
            sa.Column("id_site", sa.BigInteger(), autoincrement=True, nullable=False),
            sa.Column("id_exploitation", sa.BigInteger(), nullable=False),
            sa.Column("nom", sa.String(150), nullable=False),
            sa.Column("code_site", sa.String(50), nullable=True),
            sa.Column("localisation", sa.String(255), nullable=True),
            sa.Column("description", sa.Text(), nullable=True),
            sa.Column("latitude", sa.Numeric(10, 7), nullable=True),
            sa.Column("longitude", sa.Numeric(10, 7), nullable=True),
            sa.Column("est_actif", sa.Boolean(), server_default=sa.text("1"), nullable=False),
            sa.Column("date_creation", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
            sa.Column("date_modification", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
            sa.ForeignKeyConstraint(["id_exploitation"], ["exploitations.id_exploitation"]),
            sa.PrimaryKeyConstraint("id_site"),
            sa.UniqueConstraint("id_exploitation", "nom", name="uq_sites_exploitation_nom"),
        )

    # Best-effort columns on bassins
    bcols = {c["name"] for c in inspector.get_columns("bassins")} if "bassins" in tables else set()
    for name, col in [
        ("id_site", sa.Column("id_site", sa.BigInteger(), nullable=True)),
        ("code_bassin", sa.Column("code_bassin", sa.String(50), nullable=True)),
        ("type_bassin", sa.Column("type_bassin", sa.String(80), nullable=True)),
        ("superficie_m2", sa.Column("superficie_m2", sa.Numeric(10, 2), nullable=True)),
        ("capacite_poissons", sa.Column("capacite_poissons", sa.Integer(), nullable=True)),
        ("nombre_poissons", sa.Column("nombre_poissons", sa.Integer(), nullable=True)),
        ("date_mise_en_service", sa.Column("date_mise_en_service", sa.Date(), nullable=True)),
    ]:
        if name not in bcols:
            try:
                op.add_column("bassins", col)
            except Exception:
                pass

    if "calibrations_capteur" not in tables:
        op.create_table(
            "calibrations_capteur",
            sa.Column("id_calibration", sa.BigInteger(), autoincrement=True, nullable=False),
            sa.Column("id_capteur", sa.BigInteger(), nullable=False),
            sa.Column("id_utilisateur", sa.BigInteger(), nullable=True),
            sa.Column("methode", sa.String(120), nullable=True),
            sa.Column("resultat", sa.String(80), nullable=True),
            sa.Column("notes", sa.Text(), nullable=True),
            sa.Column("date_calibration", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
            sa.Column("date_prochaine", sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(["id_capteur"], ["capteurs.id_capteur"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id_calibration"),
        )

    if "interventions_maintenance" not in tables:
        op.create_table(
            "interventions_maintenance",
            sa.Column("id_intervention", sa.BigInteger(), autoincrement=True, nullable=False),
            sa.Column("id_exploitation", sa.BigInteger(), nullable=True),
            sa.Column("id_bassin", sa.BigInteger(), nullable=True),
            sa.Column("id_station", sa.BigInteger(), nullable=True),
            sa.Column("id_capteur", sa.BigInteger(), nullable=True),
            sa.Column("id_utilisateur", sa.BigInteger(), nullable=True),
            sa.Column("type_intervention", sa.String(80), nullable=False),
            sa.Column("titre", sa.String(150), nullable=False),
            sa.Column("compte_rendu", sa.Text(), nullable=True),
            sa.Column("pieces_remplacees", sa.Text(), nullable=True),
            sa.Column("date_intervention", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
            sa.Column("date_creation", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
            sa.PrimaryKeyConstraint("id_intervention"),
        )

    if "evenements" not in tables:
        op.create_table(
            "evenements",
            sa.Column("id_evenement", sa.BigInteger(), autoincrement=True, nullable=False),
            sa.Column("id_exploitation", sa.BigInteger(), nullable=True),
            sa.Column("id_site", sa.BigInteger(), nullable=True),
            sa.Column("id_bassin", sa.BigInteger(), nullable=True),
            sa.Column("id_station", sa.BigInteger(), nullable=True),
            sa.Column("id_capteur", sa.BigInteger(), nullable=True),
            sa.Column("type_evenement", sa.String(80), nullable=False),
            sa.Column("niveau", sa.String(20), server_default="INFO", nullable=False),
            sa.Column("titre", sa.String(150), nullable=False),
            sa.Column("message", sa.Text(), nullable=True),
            sa.Column("payload_json", sa.Text(), nullable=True),
            sa.Column("date_evenement", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
            sa.PrimaryKeyConstraint("id_evenement"),
        )


def downgrade() -> None:
    for t in (
        "evenements",
        "interventions_maintenance",
        "calibrations_capteur",
        "sites",
    ):
        try:
            op.drop_table(t)
        except Exception:
            pass
