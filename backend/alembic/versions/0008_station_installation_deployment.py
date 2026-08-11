"""station installation, deployment and heartbeat history v1.7

Revision ID: 0008_station_installation
Revises: 0007_basin_wizard_fields
Create Date: 2026-08-11
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import mysql

revision: str = "0008_station_installation"
down_revision: Union[str, None] = "0007_basin_wizard_fields"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

U64 = mysql.BIGINT(unsigned=True)
S64 = sa.BigInteger()


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    tables = inspector.get_table_names()

    if "stations" in tables:
        station_columns = {c["name"] for c in inspector.get_columns("stations")}
        if "configuration_version_appliquee" not in station_columns:
            op.add_column("stations", sa.Column("configuration_version_appliquee", sa.Integer(), nullable=True))
        if "derniere_sync_configuration" not in station_columns:
            op.add_column("stations", sa.Column("derniere_sync_configuration", sa.DateTime(), nullable=True))
        if "temperature_esp_c" not in station_columns:
            op.add_column("stations", sa.Column("temperature_esp_c", sa.Float(), nullable=True))

    inspector = sa.inspect(conn)
    tables = inspector.get_table_names()
    if "installations_techniques" not in tables:
        op.create_table(
            "installations_techniques",
            sa.Column("id_installation", S64, primary_key=True, autoincrement=True),
            sa.Column("id_bassin", U64, nullable=False),
            sa.Column("id_invitation", U64, nullable=True, unique=True),
            sa.Column("id_station", U64, nullable=True),
            sa.Column("id_technicien", U64, nullable=True),
            sa.Column("id_configuration_bassin", S64, nullable=True),
            sa.Column("statut", sa.String(40), nullable=False, server_default="PENDING"),
            sa.Column("notes", sa.Text(), nullable=True),
            sa.Column("resultat_test_json", sa.Text(), nullable=True),
            sa.Column("date_debut", sa.DateTime(), nullable=True),
            sa.Column("date_fin", sa.DateTime(), nullable=True),
            sa.Column("date_creation", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("date_modification", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.ForeignKeyConstraint(["id_bassin"], ["bassins.id_bassin"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["id_invitation"], ["invitations_station.id_invitation"], ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["id_station"], ["stations.id_station"], ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["id_technicien"], ["utilisateurs.id_utilisateur"], ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["id_configuration_bassin"], ["configurations_bassin.id_configuration_bassin"], ondelete="SET NULL"),
        )
        op.create_index("idx_installation_bassin_statut", "installations_techniques", ["id_bassin", "statut"])
        op.create_index("idx_installation_technicien", "installations_techniques", ["id_technicien"])

    if "configurations_station" not in tables:
        op.create_table(
            "configurations_station",
            sa.Column("id_configuration_station", S64, primary_key=True, autoincrement=True),
            sa.Column("id_station", U64, nullable=False),
            sa.Column("version", sa.Integer(), nullable=False),
            sa.Column("intervalle_mesure_sec", sa.Integer(), nullable=False, server_default="60"),
            sa.Column("intervalle_upload_sec", sa.Integer(), nullable=False, server_default="300"),
            sa.Column("intervalle_heartbeat_sec", sa.Integer(), nullable=False, server_default="30"),
            sa.Column("timezone", sa.String(64), nullable=False, server_default="Africa/Douala"),
            sa.Column("payload_json", sa.Text(), nullable=True),
            sa.Column("est_active", sa.Boolean(), nullable=False, server_default=sa.text("1")),
            sa.Column("date_creation", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.ForeignKeyConstraint(["id_station"], ["stations.id_station"], ondelete="CASCADE"),
            sa.UniqueConstraint("id_station", "version", name="uq_station_configuration_version"),
        )
        op.create_index("idx_station_config_active", "configurations_station", ["id_station", "est_active"])

    if "deploiements_configuration" not in tables:
        op.create_table(
            "deploiements_configuration",
            sa.Column("id_deploiement", S64, primary_key=True, autoincrement=True),
            sa.Column("id_station", U64, nullable=False),
            sa.Column("id_configuration_bassin", S64, nullable=False),
            sa.Column("id_configuration_station", S64, nullable=True),
            sa.Column("version_configuration_bassin", sa.Integer(), nullable=False),
            sa.Column("statut", sa.String(30), nullable=False, server_default="PENDING"),
            sa.Column("date_envoi", sa.DateTime(), nullable=True),
            sa.Column("date_reception", sa.DateTime(), nullable=True),
            sa.Column("date_application", sa.DateTime(), nullable=True),
            sa.Column("date_ack", sa.DateTime(), nullable=True),
            sa.Column("erreur", sa.Text(), nullable=True),
            sa.Column("date_creation", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.ForeignKeyConstraint(["id_station"], ["stations.id_station"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["id_configuration_bassin"], ["configurations_bassin.id_configuration_bassin"], ondelete="RESTRICT"),
            sa.ForeignKeyConstraint(["id_configuration_station"], ["configurations_station.id_configuration_station"], ondelete="SET NULL"),
        )
        op.create_index("idx_deployment_station_status", "deploiements_configuration", ["id_station", "statut"])

    if "heartbeats_station" not in tables:
        op.create_table(
            "heartbeats_station",
            sa.Column("id_heartbeat", S64, primary_key=True, autoincrement=True),
            sa.Column("id_station", U64, nullable=False),
            sa.Column("rssi_wifi", sa.Integer(), nullable=True),
            sa.Column("batterie_pct", sa.Float(), nullable=True),
            sa.Column("tension_v", sa.Float(), nullable=True),
            sa.Column("uptime_secondes", sa.Integer(), nullable=True),
            sa.Column("version_firmware", sa.String(50), nullable=True),
            sa.Column("message", sa.String(500), nullable=True),
            sa.Column("date_reception", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.ForeignKeyConstraint(["id_station"], ["stations.id_station"], ondelete="CASCADE"),
        )
        op.create_index("idx_heartbeat_station_date", "heartbeats_station", ["id_station", "date_reception"])


def downgrade() -> None:
    pass
