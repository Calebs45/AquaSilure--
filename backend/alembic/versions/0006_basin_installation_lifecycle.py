"""basin operational lifecycle v1.5

Revision ID: 0006_installation_lifecycle
Revises: 0005_reference_v14
Create Date: 2026-08-10

Add a lifecycle distinct from the legacy production status.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0006_installation_lifecycle"
down_revision: Union[str, None] = "0005_reference_v14"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    if "bassins" not in inspector.get_table_names():
        return
    columns = {column["name"] for column in inspector.get_columns("bassins")}
    if "statut_operationnel" not in columns:
        op.add_column(
            "bassins",
            sa.Column(
                "statut_operationnel",
                sa.String(40),
                nullable=False,
                server_default="CONFIGURATION_REQUIRED",
            ),
        )
        op.create_index("idx_bassins_statut_operationnel", "bassins", ["statut_operationnel"])


def downgrade() -> None:
    # Keep lifecycle history compatible with installed clients; no destructive downgrade.
    pass
