"""Installation, station configuration, deployment and heartbeat history models."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import BigInteger, Boolean, DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class InstallationTechnique(Base):
    """Human workflow connecting a validated basin configuration to a physical station."""

    __tablename__ = "installations_techniques"

    id_installation: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    id_bassin: Mapped[int] = mapped_column(BigInteger, ForeignKey("bassins.id_bassin", ondelete="CASCADE"), nullable=False, index=True)
    id_invitation: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("invitations_station.id_invitation", ondelete="SET NULL"), nullable=True, unique=True)
    id_station: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("stations.id_station", ondelete="SET NULL"), nullable=True, index=True)
    id_technicien: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("utilisateurs.id_utilisateur", ondelete="SET NULL"), nullable=True, index=True)
    id_configuration_bassin: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("configurations_bassin.id_configuration_bassin", ondelete="SET NULL"), nullable=True)
    statut: Mapped[str] = mapped_column(String(40), nullable=False, default="PENDING", server_default="PENDING", index=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    resultat_test_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    date_debut: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    date_fin: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    date_creation: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.current_timestamp())
    date_modification: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.current_timestamp(), onupdate=func.current_timestamp())


class StationConfiguration(Base):
    """Versioned firmware-facing station settings. Biological ranges remain basin configuration data."""

    __tablename__ = "configurations_station"

    id_configuration_station: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    id_station: Mapped[int] = mapped_column(BigInteger, ForeignKey("stations.id_station", ondelete="CASCADE"), nullable=False, index=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    intervalle_mesure_sec: Mapped[int] = mapped_column(Integer, nullable=False, default=60, server_default="60")
    intervalle_upload_sec: Mapped[int] = mapped_column(Integer, nullable=False, default=300, server_default="300")
    intervalle_heartbeat_sec: Mapped[int] = mapped_column(Integer, nullable=False, default=30, server_default="30")
    timezone: Mapped[str] = mapped_column(String(64), nullable=False, default="Africa/Douala", server_default="Africa/Douala")
    payload_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    est_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="1")
    date_creation: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.current_timestamp())


class ConfigurationDeployment(Base):
    """Auditable delivery lifecycle for a basin/station configuration."""

    __tablename__ = "deploiements_configuration"

    id_deploiement: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    id_station: Mapped[int] = mapped_column(BigInteger, ForeignKey("stations.id_station", ondelete="CASCADE"), nullable=False, index=True)
    id_configuration_bassin: Mapped[int] = mapped_column(BigInteger, ForeignKey("configurations_bassin.id_configuration_bassin", ondelete="RESTRICT"), nullable=False)
    id_configuration_station: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("configurations_station.id_configuration_station", ondelete="SET NULL"), nullable=True)
    version_configuration_bassin: Mapped[int] = mapped_column(Integer, nullable=False)
    statut: Mapped[str] = mapped_column(String(30), nullable=False, default="PENDING", server_default="PENDING", index=True)
    date_envoi: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    date_reception: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    date_application: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    date_ack: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    erreur: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    date_creation: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.current_timestamp())


class HeartbeatStation(Base):
    """Historical heartbeat samples; Station keeps only the latest state."""

    __tablename__ = "heartbeats_station"

    id_heartbeat: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    id_station: Mapped[int] = mapped_column(BigInteger, ForeignKey("stations.id_station", ondelete="CASCADE"), nullable=False, index=True)
    rssi_wifi: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    batterie_pct: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    tension_v: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    uptime_secondes: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    version_firmware: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    message: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    date_reception: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.current_timestamp(), index=True)
