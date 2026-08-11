"""basin creation wizard fields v1.6

Revision ID: 0007_basin_wizard_fields
Revises: 0006_installation_lifecycle
Create Date: 2026-08-11

Adds optional physical/context fields without changing existing bassin records.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0007_basin_wizard_fields"
down_revision: Union[str, None] = "0006_installation_lifecycle"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if "bassins" not in inspector.get_table_names():
        return
    columns = {column["name"] for column in inspector.get_columns("bassins")}
    if "profondeur_max_m" not in columns:
        op.add_column("bassins", sa.Column("profondeur_max_m", sa.Numeric(6, 2), nullable=True))
    if "description" not in columns:
        op.add_column("bassins", sa.Column("description", sa.Text(), nullable=True))


def downgrade() -> None:
    pass
