"""Validation helpers for IoT measurement payloads (MVP hardening)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Sequence

from app.config.settings import settings
from app.core.exceptions import BadRequestError


def normalize_naive_utc(dt: datetime) -> datetime:
    if dt.tzinfo is not None:
        return dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def validate_lot_timestamp(date_mesure: datetime) -> datetime:
    """Reject timestamps too far in the past/future (clock skew / replay)."""
    ts = normalize_naive_utc(date_mesure)
    now = datetime.now(timezone.utc).replace(tzinfo=None)

    max_future = timedelta(minutes=settings.iot_reject_future_skew_minutes)
    if ts > now + max_future:
        raise BadRequestError(
            f"date_mesure trop dans le futur "
            f"(tolérance +{settings.iot_reject_future_skew_minutes} min)."
        )

    max_past = timedelta(hours=settings.iot_max_timestamp_skew_hours)
    if ts < now - max_past:
        raise BadRequestError(
            f"date_mesure trop ancienne "
            f"(max {settings.iot_max_timestamp_skew_hours} h)."
        )
    return ts


def validate_mesures_count(mesures: Sequence[object]) -> None:
    n = len(mesures)
    if n < 1:
        raise BadRequestError("Le lot doit contenir au moins une mesure.")
    if n > settings.iot_max_mesures_per_lot:
        raise BadRequestError(
            f"Trop de mesures dans le lot "
            f"(max {settings.iot_max_mesures_per_lot})."
        )


def validate_numeric_values(mesures: Sequence[object]) -> None:
    for m in mesures:
        valeur = getattr(m, "valeur", None)
        if valeur is None:
            raise BadRequestError("Mesure sans valeur.")
        try:
            v = float(valeur)
        except (TypeError, ValueError) as exc:
            raise BadRequestError("Valeur de mesure non numérique.") from exc
        if v != v:  # NaN
            raise BadRequestError("Valeur de mesure invalide (NaN).")
        if abs(v) > 1e9:
            raise BadRequestError("Valeur de mesure hors plage acceptable.")
