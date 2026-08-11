"""Calcul des Health Scores (bassin / station / capteur) — heuristiques MVP."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Optional, Sequence

from app.models.enums import EtatBienEtre, StatutCapteur, StatutStation


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _clamp(v: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, v))


@dataclass
class HealthBreakdown:
    score: float
    label: str
    details: dict


def label_from_score(score: float) -> str:
    if score >= 90:
        return "Excellent"
    if score >= 75:
        return "Bon"
    if score >= 55:
        return "A surveiller"
    if score >= 35:
        return "Degrade"
    return "Critique"


def score_from_ibt_etat(score_ibt: Optional[float], etat: Optional[EtatBienEtre]) -> float:
    if score_ibt is not None:
        return _clamp(float(score_ibt))
    if etat == EtatBienEtre.EXCELLENT:
        return 95.0
    if etat == EtatBienEtre.BON:
        return 80.0
    if etat == EtatBienEtre.A_SURVEILLER:
        return 55.0
    if etat == EtatBienEtre.CRITIQUE:
        return 30.0
    return 50.0


def bassin_health_score(
    *,
    score_ibt: Optional[float],
    etat: Optional[EtatBienEtre],
    nb_capteurs: int,
    nb_capteurs_actifs: int,
    nb_stations: int,
    nb_stations_en_ligne: int,
    alertes_ouvertes: int,
    alertes_critiques: int,
    derniere_mesure_age_sec: Optional[float],
) -> HealthBreakdown:
    base = score_from_ibt_etat(score_ibt, etat)
    details = {"ibt_component": round(base, 2)}

    # Disponibilité capteurs
    if nb_capteurs <= 0:
        cap_factor = 0.55
        details["capteurs"] = "aucun"
    else:
        ratio = nb_capteurs_actifs / nb_capteurs
        cap_factor = 0.7 + 0.3 * ratio
        details["capteurs_actifs_ratio"] = round(ratio, 3)

    # Stations en ligne
    if nb_stations <= 0:
        st_factor = 0.6
        details["stations"] = "aucune"
    else:
        ratio_s = nb_stations_en_ligne / nb_stations
        st_factor = 0.75 + 0.25 * ratio_s
        details["stations_en_ligne_ratio"] = round(ratio_s, 3)

    # Fraîcheur données
    freshness = 1.0
    if derniere_mesure_age_sec is None:
        freshness = 0.5
        details["fraicheur"] = "aucune_mesure"
    elif derniere_mesure_age_sec > 3600:
        freshness = 0.55
        details["fraicheur"] = "stale_>1h"
    elif derniere_mesure_age_sec > 600:
        freshness = 0.8
        details["fraicheur"] = "delayed_>10m"
    else:
        details["fraicheur"] = "ok"

    # Pénalités alertes
    penalty = min(35.0, alertes_ouvertes * 3.0 + alertes_critiques * 8.0)
    details["penalty_alertes"] = penalty

    score = _clamp(base * cap_factor * st_factor * freshness - penalty)
    return HealthBreakdown(score=round(score, 1), label=label_from_score(score), details=details)


def station_health_score(
    *,
    statut: StatutStation,
    derniere_activite: Optional[datetime],
    rssi_wifi: Optional[int],
    batterie_pct: Optional[float],
    nb_capteurs: int,
    nb_capteurs_actifs: int,
    nb_redemarrages: int = 0,
) -> HealthBreakdown:
    score = 100.0
    details: dict = {}

    if statut == StatutStation.DESACTIVEE:
        return HealthBreakdown(0.0, "Critique", {"statut": "DESACTIVEE"})
    if statut == StatutStation.HORS_LIGNE:
        score -= 40
        details["statut"] = "HORS_LIGNE"
    elif statut == StatutStation.MAINTENANCE:
        score -= 15
        details["statut"] = "MAINTENANCE"
    else:
        details["statut"] = statut.value if hasattr(statut, "value") else str(statut)

    if derniere_activite is None:
        score -= 25
        details["activite"] = "jamais"
    else:
        age = (_now() - derniere_activite).total_seconds()
        details["age_activite_sec"] = int(age)
        if age > 3600:
            score -= 30
        elif age > 300:
            score -= 12

    if rssi_wifi is not None:
        details["rssi"] = rssi_wifi
        if rssi_wifi < -85:
            score -= 15
        elif rssi_wifi < -70:
            score -= 8

    if batterie_pct is not None:
        details["batterie_pct"] = batterie_pct
        if batterie_pct < 15:
            score -= 20
        elif batterie_pct < 30:
            score -= 10

    if nb_capteurs > 0:
        ratio = nb_capteurs_actifs / nb_capteurs
        details["capteurs_ratio"] = round(ratio, 3)
        score -= (1.0 - ratio) * 20

    if nb_redemarrages > 10:
        score -= 10
        details["redemarrages"] = nb_redemarrages

    score = _clamp(score)
    return HealthBreakdown(score=round(score, 1), label=label_from_score(score), details=details)


def capteur_health_score(
    *,
    statut: StatutCapteur,
    derniere_mesure_age_sec: Optional[float],
    date_calibrage: Optional[datetime],
    date_prochaine_calibration: Optional[datetime],
    valeurs_recentes: Optional[Sequence[float]] = None,
) -> HealthBreakdown:
    score = 100.0
    details: dict = {}

    st = statut.value if hasattr(statut, "value") else str(statut)
    details["statut"] = st
    if statut == StatutCapteur.DEFAILLANT:
        score -= 50
    elif statut == StatutCapteur.DESACTIVE:
        score -= 40
    elif statut == StatutCapteur.MAINTENANCE:
        score -= 15

    if derniere_mesure_age_sec is None:
        score -= 25
        details["fraicheur"] = "aucune"
    elif derniere_mesure_age_sec > 3600:
        score -= 30
        details["fraicheur"] = "stale"
    elif derniere_mesure_age_sec > 600:
        score -= 12
        details["fraicheur"] = "delayed"

    if date_prochaine_calibration and date_prochaine_calibration < _now():
        score -= 15
        details["calibration"] = "en_retard"
    elif date_calibrage is None:
        score -= 5
        details["calibration"] = "inconnue"
    else:
        details["calibration"] = "ok"

    # Détection valeur figée (même valeur répétée)
    if valeurs_recentes and len(valeurs_recentes) >= 5:
        uniq = {round(v, 4) for v in valeurs_recentes}
        if len(uniq) == 1:
            score -= 25
            details["anomalie"] = "valeur_figee"

    score = _clamp(score)
    return HealthBreakdown(score=round(score, 1), label=label_from_score(score), details=details)
