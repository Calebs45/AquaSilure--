"""Biological reference catalog and versioned basin configuration models (v1.4)."""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from sqlalchemy import BigInteger, Boolean, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class Espece(Base):
    """Validated or provisional aquaculture species reference."""

    __tablename__ = "especes"

    id_espece: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    nom_scientifique: Mapped[str] = mapped_column(String(150), nullable=False, unique=True)
    nom_commun: Mapped[str] = mapped_column(String(150), nullable=False)
    famille: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    image_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    statut_validation: Mapped[str] = mapped_column(String(20), nullable=False, default="PROVISOIRE", server_default="PROVISOIRE")
    est_actif: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="1")
    date_creation: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.current_timestamp())
    date_modification: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.current_timestamp(), onupdate=func.current_timestamp())

    parametres_references: Mapped[List["ParametreReference"]] = relationship(
        "ParametreReference", back_populates="espece", cascade="save-update, merge"
    )


class TypeParametre(Base):
    """Extensible business parameter catalog, mapped to legacy sensor codes when applicable."""

    __tablename__ = "types_parametre"

    id_type_parametre: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    libelle: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    unite_defaut: Mapped[str] = mapped_column(String(20), nullable=False)
    code_capteur_legacy: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, unique=True)
    est_actif: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="1")
    date_creation: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.current_timestamp())
    date_modification: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.current_timestamp(), onupdate=func.current_timestamp())

    parametres_references: Mapped[List["ParametreReference"]] = relationship(
        "ParametreReference", back_populates="type_parametre", cascade="save-update, merge"
    )


class ParametreReference(Base):
    """Versioned biological range for one species and one parameter type."""

    __tablename__ = "parametres_reference"
    __table_args__ = (
        UniqueConstraint("id_espece", "id_type_parametre", "version", name="uq_ref_espece_param_version"),
    )

    id_parametre_reference: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    id_espece: Mapped[int] = mapped_column(BigInteger, ForeignKey("especes.id_espece", ondelete="RESTRICT"), nullable=False, index=True)
    id_type_parametre: Mapped[int] = mapped_column(BigInteger, ForeignKey("types_parametre.id_type_parametre", ondelete="RESTRICT"), nullable=False, index=True)
    unite: Mapped[str] = mapped_column(String(20), nullable=False)
    minimum: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    maximum: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    optimum_min: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    optimum_max: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    avertissement_min: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    avertissement_max: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    critique_min: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    critique_max: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    source: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    statut_validation: Mapped[str] = mapped_column(String(20), nullable=False, default="PROVISOIRE", server_default="PROVISOIRE")
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    est_actif: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="1")
    date_creation: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.current_timestamp())
    date_modification: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.current_timestamp(), onupdate=func.current_timestamp())

    espece: Mapped["Espece"] = relationship("Espece", back_populates="parametres_references")
    type_parametre: Mapped["TypeParametre"] = relationship("TypeParametre", back_populates="parametres_references")


class ConfigurationBassin(Base):
    """Versioned, user-approved operational configuration for a basin."""

    __tablename__ = "configurations_bassin"
    __table_args__ = (UniqueConstraint("id_bassin", "version", name="uq_configuration_bassin_version"),)

    id_configuration_bassin: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    id_bassin: Mapped[int] = mapped_column(BigInteger, ForeignKey("bassins.id_bassin", ondelete="CASCADE"), nullable=False, index=True)
    id_espece: Mapped[int] = mapped_column(BigInteger, ForeignKey("especes.id_espece", ondelete="RESTRICT"), nullable=False, index=True)
    id_utilisateur_createur: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("utilisateurs.id_utilisateur", ondelete="SET NULL"), nullable=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    statut: Mapped[str] = mapped_column(String(20), nullable=False, default="BROUILLON", server_default="BROUILLON")
    origine: Mapped[str] = mapped_column(String(30), nullable=False, default="REFERENCE", server_default="REFERENCE")
    motif: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    est_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    date_activation: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    date_creation: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.current_timestamp())

    parametres: Mapped[List["ConfigurationBassinParametre"]] = relationship(
        "ConfigurationBassinParametre", back_populates="configuration", cascade="all, delete-orphan"
    )


class ConfigurationBassinParametre(Base):
    """Concrete ranges copied from a reference then overridden for one basin version."""

    __tablename__ = "configuration_bassin_parametres"
    __table_args__ = (UniqueConstraint("id_configuration_bassin", "id_type_parametre", name="uq_configuration_parametre"),)

    id_configuration_bassin_parametre: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    id_configuration_bassin: Mapped[int] = mapped_column(BigInteger, ForeignKey("configurations_bassin.id_configuration_bassin", ondelete="CASCADE"), nullable=False)
    id_type_parametre: Mapped[int] = mapped_column(BigInteger, ForeignKey("types_parametre.id_type_parametre", ondelete="RESTRICT"), nullable=False)
    id_parametre_reference: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("parametres_reference.id_parametre_reference", ondelete="SET NULL"), nullable=True)
    unite: Mapped[str] = mapped_column(String(20), nullable=False)
    minimum: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    maximum: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    optimum_min: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    optimum_max: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    avertissement_min: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    avertissement_max: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    critique_min: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    critique_max: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    est_actif: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="1")

    configuration: Mapped["ConfigurationBassin"] = relationship("ConfigurationBassin", back_populates="parametres")
    type_parametre: Mapped["TypeParametre"] = relationship("TypeParametre", foreign_keys=[id_type_parametre])


class HistoriqueConfiguration(Base):
    """Immutable audit log dedicated to biological basin configuration changes."""

    __tablename__ = "historique_configurations"

    id_historique_configuration: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    id_configuration_bassin: Mapped[int] = mapped_column(BigInteger, ForeignKey("configurations_bassin.id_configuration_bassin", ondelete="CASCADE"), nullable=False, index=True)
    id_utilisateur: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("utilisateurs.id_utilisateur", ondelete="SET NULL"), nullable=True)
    action: Mapped[str] = mapped_column(String(80), nullable=False)
    motif: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    ancienne_valeur: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    nouvelle_valeur: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    date_creation: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.current_timestamp())
