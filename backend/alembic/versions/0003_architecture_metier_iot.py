"""architecture v1.2 — role_plateforme, station hardware, invitations

Revision ID: 0003_arch_v12
Revises: 0002_members_ext
Create Date: 2026-08-02
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0003_arch_v12"
down_revision: Union[str, None] = "0002_members_ext"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)

    cols = [c["name"] for c in inspector.get_columns("utilisateurs")]
    if "role_plateforme" not in cols:
        op.add_column(
            "utilisateurs",
            sa.Column(
                "role_plateforme",
                sa.String(30),
                nullable=False,
                server_default="CLIENT",
            ),
        )

    scols = [c["name"] for c in inspector.get_columns("stations")]
    if "numero_serie" not in scols:
        op.add_column("stations", sa.Column("numero_serie", sa.String(100), nullable=True))
    if "adresse_mac" not in scols:
        op.add_column("stations", sa.Column("adresse_mac", sa.String(30), nullable=True))
    if "rssi_wifi" not in scols:
        op.add_column("stations", sa.Column("rssi_wifi", sa.Integer(), nullable=True))

    tables = inspector.get_table_names()
    if "invitations_station" not in tables:
        op.create_table(
            "invitations_station",
            sa.Column("id_invitation", sa.BigInteger(), autoincrement=True, nullable=False),
            sa.Column("id_bassin", sa.BigInteger(), nullable=False),
            sa.Column("id_utilisateur_createur", sa.BigInteger(), nullable=True),
            sa.Column("code_activation", sa.String(32), nullable=False),
            sa.Column("statut", sa.String(20), nullable=False, server_default="EN_ATTENTE"),
            sa.Column("id_station", sa.BigInteger(), nullable=True),
            sa.Column("date_expiration", sa.DateTime(), nullable=False),
            sa.Column("date_utilisation", sa.DateTime(), nullable=True),
            sa.Column(
                "date_creation",
                sa.DateTime(),
                server_default=sa.text("CURRENT_TIMESTAMP"),
                nullable=False,
            ),
            sa.ForeignKeyConstraint(["id_bassin"], ["bassins.id_bassin"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(
                ["id_utilisateur_createur"],
                ["utilisateurs.id_utilisateur"],
                ondelete="SET NULL",
            ),
            sa.ForeignKeyConstraint(
                ["id_station"], ["stations.id_station"], ondelete="SET NULL"
            ),
            sa.PrimaryKeyConstraint("id_invitation"),
            sa.UniqueConstraint("code_activation"),
        )


def downgrade() -> None:
    op.drop_table("invitations_station")
