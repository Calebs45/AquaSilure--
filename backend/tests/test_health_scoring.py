"""Unit tests for health score heuristics."""

from datetime import datetime, timedelta, timezone

from app.models.enums import EtatBienEtre, StatutCapteur, StatutStation
from app.services.health_scoring import (
    bassin_health_score,
    capteur_health_score,
    station_health_score,
)


def test_bassin_health_excellent():
    h = bassin_health_score(
        score_ibt=95,
        etat=EtatBienEtre.EXCELLENT,
        nb_capteurs=4,
        nb_capteurs_actifs=4,
        nb_stations=1,
        nb_stations_en_ligne=1,
        alertes_ouvertes=0,
        alertes_critiques=0,
        derniere_mesure_age_sec=20,
    )
    assert h.score >= 85
    assert h.label in {"Excellent", "Bon"}


def test_bassin_health_penalized_by_alerts():
    h = bassin_health_score(
        score_ibt=90,
        etat=EtatBienEtre.EXCELLENT,
        nb_capteurs=4,
        nb_capteurs_actifs=4,
        nb_stations=1,
        nb_stations_en_ligne=1,
        alertes_ouvertes=3,
        alertes_critiques=2,
        derniere_mesure_age_sec=20,
    )
    assert h.score < 90


def test_station_offline_low_score():
    h = station_health_score(
        statut=StatutStation.HORS_LIGNE,
        derniere_activite=datetime.now(timezone.utc).replace(tzinfo=None)
        - timedelta(hours=2),
        rssi_wifi=-90,
        batterie_pct=10,
        nb_capteurs=3,
        nb_capteurs_actifs=1,
    )
    assert h.score < 50


def test_capteur_frozen_values():
    h = capteur_health_score(
        statut=StatutCapteur.ACTIF,
        derniere_mesure_age_sec=10,
        date_calibrage=datetime.now(timezone.utc).replace(tzinfo=None),
        date_prochaine_calibration=None,
        valeurs_recentes=[27.0] * 8,
    )
    assert "anomalie" in h.details
    assert h.score < 90
