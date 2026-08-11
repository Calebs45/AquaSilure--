"""members est_actif + journaux_audit + notifications

Revision ID: 0002_members_ext
Revises: 0001_baseline
Create Date: 2026-08-02

Additive extension for membership activation, audit trail and notifications.
Equivalent SQL: sql/aquasilure_extension_members_v1_1.sql
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002_members_ext"
down_revision: Union[str, None] = "0001_baseline"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    cols = [c["name"] for c in inspector.get_columns("membres_exploitation")]
    if "est_actif" not in cols:
        op.add_column(
            "membres_exploitation",
            sa.Column(
                "est_actif",
                sa.Boolean(),
                nullable=False,
                server_default=sa.text("1"),
            ),
        )

    tables = inspector.get_table_names()
    if "journaux_audit" not in tables:
        op.create_table(
            "journaux_audit",
            sa.Column("id_audit", sa.BigInteger(), autoincrement=True, nullable=False),
            sa.Column("id_exploitation", sa.BigInteger(), nullable=True),
            sa.Column("id_acteur", sa.BigInteger(), nullable=True),
            sa.Column("id_cible", sa.BigInteger(), nullable=True),
            sa.Column("action", sa.String(length=80), nullable=False),
            sa.Column("entite", sa.String(length=80), nullable=False),
            sa.Column("ancienne_valeur", sa.Text(), nullable=True),
            sa.Column("nouvelle_valeur", sa.Text(), nullable=True),
            sa.Column("ip_adresse", sa.String(length=45), nullable=True),
            sa.Column("detail", sa.Text(), nullable=True),
            sa.Column(
                "date_creation",
                sa.DateTime(),
                server_default=sa.text("CURRENT_TIMESTAMP(3)"),
                nullable=False,
            ),
            sa.ForeignKeyConstraint(
                ["id_exploitation"],
                ["exploitations.id_exploitation"],
                ondelete="SET NULL",
                onupdate="CASCADE",
            ),
            sa.ForeignKeyConstraint(
                ["id_acteur"],
                ["utilisateurs.id_utilisateur"],
                ondelete="SET NULL",
                onupdate="CASCADE",
            ),
            sa.ForeignKeyConstraint(
                ["id_cible"],
                ["utilisateurs.id_utilisateur"],
                ondelete="SET NULL",
                onupdate="CASCADE",
            ),
            sa.PrimaryKeyConstraint("id_audit"),
        )

    if "notifications" not in tables:
        op.create_table(
            "notifications",
            sa.Column(
                "id_notification", sa.BigInteger(), autoincrement=True, nullable=False
            ),
            sa.Column("id_utilisateur", sa.BigInteger(), nullable=False),
            sa.Column("id_exploitation", sa.BigInteger(), nullable=True),
            sa.Column("type_notification", sa.String(length=80), nullable=False),
            sa.Column("titre", sa.String(length=150), nullable=False),
            sa.Column("message", sa.Text(), nullable=False),
            sa.Column(
                "est_lue", sa.Boolean(), server_default=sa.text("0"), nullable=False
            ),
            sa.Column(
                "date_creation",
                sa.DateTime(),
                server_default=sa.text("CURRENT_TIMESTAMP(3)"),
                nullable=False,
            ),
            sa.Column("date_lecture", sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(
                ["id_utilisateur"],
                ["utilisateurs.id_utilisateur"],
                ondelete="CASCADE",
                onupdate="CASCADE",
            ),
            sa.ForeignKeyConstraint(
                ["id_exploitation"],
                ["exploitations.id_exploitation"],
                ondelete="SET NULL",
                onupdate="CASCADE",
            ),
            sa.PrimaryKeyConstraint("id_notification"),
        )


def downgrade() -> None:
    op.drop_table("notifications")
    op.drop_table("journaux_audit")
    # Keep est_actif on downgrade to avoid data loss; drop explicitly if needed:
    # op.drop_column("membres_exploitation", "est_actif")
