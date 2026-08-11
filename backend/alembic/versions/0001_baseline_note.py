"""baseline — schema managed by sql/aquasilure_schema_v1.sql

Revision ID: 0001_baseline
Revises:
Create Date: 2026-08-01

This revision is intentionally a no-op.

The production schema (tables, CHECKs, triggers, views) is defined in:
  sql/aquasilure_schema_v1.sql

Apply that script to bootstrap a database, then stamp Alembic:

  alembic stamp 0001_baseline

Subsequent incremental migrations can be generated with:

  alembic revision --autogenerate -m "describe change"
"""

from typing import Sequence, Union

revision: str = "0001_baseline"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """No-op: canonical schema is the SQL script."""
    pass


def downgrade() -> None:
    """No-op baseline."""
    pass
