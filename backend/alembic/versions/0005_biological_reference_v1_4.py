"""biological references and versioned basin configurations v1.4

Revision ID: 0005_reference_v14
Revises: 0004_supervision
Create Date: 2026-08-10

Additive migration. It deliberately preserves legacy `bassins.espece` and
`seuils` so the existing IoT Decision Engine continues to operate.

MySQL note: the legacy schema uses BIGINT UNSIGNED for primary keys. New
columns that reference legacy tables therefore use BIGINT UNSIGNED too.
Catalog tables use signed BIGINT consistently with the SQLAlchemy ORM model.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import mysql

revision: str = "0005_reference_v14"
down_revision: Union[str, None] = "0004_supervision"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Match legacy MySQL PKs (bassins/utilisateurs) exactly. A FK cannot reference
# a signed column from an unsigned column, or inversely (MySQL error 3780).
U64 = mysql.BIGINT(unsigned=True)
S64 = sa.BigInteger()


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    tables = inspector.get_table_names()

    # Catalog keys are internally consistent signed BIGINT columns.
    if "especes" not in tables:
        op.create_table(
            "especes",
            sa.Column("id_espece", S64, primary_key=True, autoincrement=True),
            sa.Column("code", sa.String(50), nullable=False, unique=True),
            sa.Column("nom_scientifique", sa.String(150), nullable=False, unique=True),
            sa.Column("nom_commun", sa.String(150), nullable=False),
            sa.Column("famille", sa.String(120), nullable=True),
            sa.Column("description", sa.Text(), nullable=True),
            sa.Column("image_url", sa.String(500), nullable=True),
            sa.Column("statut_validation", sa.String(20), nullable=False, server_default="PROVISOIRE"),
            sa.Column("est_actif", sa.Boolean(), nullable=False, server_default=sa.text("1")),
            sa.Column("date_creation", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("date_modification", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    if "types_parametre" not in tables:
        op.create_table(
            "types_parametre",
            sa.Column("id_type_parametre", S64, primary_key=True, autoincrement=True),
            sa.Column("code", sa.String(50), nullable=False, unique=True),
            sa.Column("libelle", sa.String(120), nullable=False),
            sa.Column("description", sa.Text(), nullable=True),
            sa.Column("unite_defaut", sa.String(20), nullable=False),
            sa.Column("code_capteur_legacy", sa.String(50), nullable=True, unique=True),
            sa.Column("est_actif", sa.Boolean(), nullable=False, server_default=sa.text("1")),
            sa.Column("date_creation", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("date_modification", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    inspector = sa.inspect(conn)
    tables = inspector.get_table_names()
    if "parametres_reference" not in tables:
        op.create_table(
            "parametres_reference",
            sa.Column("id_parametre_reference", S64, primary_key=True, autoincrement=True),
            sa.Column("id_espece", S64, nullable=False),
            sa.Column("id_type_parametre", S64, nullable=False),
            sa.Column("unite", sa.String(20), nullable=False),
            sa.Column("minimum", sa.Float(), nullable=True),
            sa.Column("maximum", sa.Float(), nullable=True),
            sa.Column("optimum_min", sa.Float(), nullable=True),
            sa.Column("optimum_max", sa.Float(), nullable=True),
            sa.Column("avertissement_min", sa.Float(), nullable=True),
            sa.Column("avertissement_max", sa.Float(), nullable=True),
            sa.Column("critique_min", sa.Float(), nullable=True),
            sa.Column("critique_max", sa.Float(), nullable=True),
            sa.Column("description", sa.Text(), nullable=True),
            sa.Column("source", sa.String(255), nullable=True),
            sa.Column("statut_validation", sa.String(20), nullable=False, server_default="PROVISOIRE"),
            sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("est_actif", sa.Boolean(), nullable=False, server_default=sa.text("1")),
            sa.Column("date_creation", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("date_modification", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.ForeignKeyConstraint(["id_espece"], ["especes.id_espece"], ondelete="RESTRICT"),
            sa.ForeignKeyConstraint(["id_type_parametre"], ["types_parametre.id_type_parametre"], ondelete="RESTRICT"),
            sa.UniqueConstraint("id_espece", "id_type_parametre", "version", name="uq_ref_espece_param_version"),
        )
        op.create_index("idx_ref_espece_actif", "parametres_reference", ["id_espece", "est_actif"])

    inspector = sa.inspect(conn)
    tables = inspector.get_table_names()
    if "bassins" in tables:
        bcols = {column["name"] for column in inspector.get_columns("bassins")}
        if "id_espece" not in bcols:
            # References signed `especes.id_espece`, so this FK column is signed too.
            op.add_column("bassins", sa.Column("id_espece", S64, nullable=True))
            op.create_index("idx_bassins_espece", "bassins", ["id_espece"])
            op.create_foreign_key("fk_bassins_espece", "bassins", "especes", ["id_espece"], ["id_espece"], ondelete="SET NULL", onupdate="CASCADE")

    inspector = sa.inspect(conn)
    tables = inspector.get_table_names()
    if "configurations_bassin" not in tables:
        op.create_table(
            "configurations_bassin",
            sa.Column("id_configuration_bassin", S64, primary_key=True, autoincrement=True),
            # Legacy bassins.id_bassin is BIGINT UNSIGNED.
            sa.Column("id_bassin", U64, nullable=False),
            sa.Column("id_espece", S64, nullable=False),
            # Legacy utilisateurs.id_utilisateur is BIGINT UNSIGNED.
            sa.Column("id_utilisateur_createur", U64, nullable=True),
            sa.Column("version", sa.Integer(), nullable=False),
            sa.Column("statut", sa.String(20), nullable=False, server_default="BROUILLON"),
            sa.Column("origine", sa.String(30), nullable=False, server_default="REFERENCE"),
            sa.Column("motif", sa.Text(), nullable=True),
            sa.Column("est_active", sa.Boolean(), nullable=False, server_default=sa.text("0")),
            sa.Column("date_activation", sa.DateTime(), nullable=True),
            sa.Column("date_creation", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.ForeignKeyConstraint(["id_bassin"], ["bassins.id_bassin"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["id_espece"], ["especes.id_espece"], ondelete="RESTRICT"),
            sa.ForeignKeyConstraint(["id_utilisateur_createur"], ["utilisateurs.id_utilisateur"], ondelete="SET NULL"),
            sa.UniqueConstraint("id_bassin", "version", name="uq_configuration_bassin_version"),
        )
        op.create_index("idx_configuration_bassin_active", "configurations_bassin", ["id_bassin", "est_active"])

    inspector = sa.inspect(conn)
    tables = inspector.get_table_names()
    if "configuration_bassin_parametres" not in tables:
        op.create_table(
            "configuration_bassin_parametres",
            sa.Column("id_configuration_bassin_parametre", S64, primary_key=True, autoincrement=True),
            sa.Column("id_configuration_bassin", S64, nullable=False),
            sa.Column("id_type_parametre", S64, nullable=False),
            sa.Column("id_parametre_reference", S64, nullable=True),
            sa.Column("unite", sa.String(20), nullable=False),
            sa.Column("minimum", sa.Float(), nullable=True),
            sa.Column("maximum", sa.Float(), nullable=True),
            sa.Column("optimum_min", sa.Float(), nullable=True),
            sa.Column("optimum_max", sa.Float(), nullable=True),
            sa.Column("avertissement_min", sa.Float(), nullable=True),
            sa.Column("avertissement_max", sa.Float(), nullable=True),
            sa.Column("critique_min", sa.Float(), nullable=True),
            sa.Column("critique_max", sa.Float(), nullable=True),
            sa.Column("est_actif", sa.Boolean(), nullable=False, server_default=sa.text("1")),
            sa.ForeignKeyConstraint(["id_configuration_bassin"], ["configurations_bassin.id_configuration_bassin"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["id_type_parametre"], ["types_parametre.id_type_parametre"], ondelete="RESTRICT"),
            sa.ForeignKeyConstraint(["id_parametre_reference"], ["parametres_reference.id_parametre_reference"], ondelete="SET NULL"),
            sa.UniqueConstraint("id_configuration_bassin", "id_type_parametre", name="uq_configuration_parametre"),
        )

    if "historique_configurations" not in tables:
        op.create_table(
            "historique_configurations",
            sa.Column("id_historique_configuration", S64, primary_key=True, autoincrement=True),
            sa.Column("id_configuration_bassin", S64, nullable=False),
            sa.Column("id_utilisateur", U64, nullable=True),
            sa.Column("action", sa.String(80), nullable=False),
            sa.Column("motif", sa.Text(), nullable=True),
            sa.Column("ancienne_valeur", sa.Text(), nullable=True),
            sa.Column("nouvelle_valeur", sa.Text(), nullable=True),
            sa.Column("date_creation", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.ForeignKeyConstraint(["id_configuration_bassin"], ["configurations_bassin.id_configuration_bassin"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["id_utilisateur"], ["utilisateurs.id_utilisateur"], ondelete="SET NULL"),
        )
        op.create_index("idx_histo_configuration_date", "historique_configurations", ["id_configuration_bassin", "date_creation"])


def downgrade() -> None:
    # Configurations and references can be removed only after an explicit data export.
    # No destructive automatic downgrade is provided for this additive domain migration.
    pass
