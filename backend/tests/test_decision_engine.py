"""Unit tests for the Smart Decision Engine (no DB required)."""

from app.models.capteur import Capteur
from app.models.enums import (
    EtatBienEtre,
    GraviteAlerte,
    QualiteMesure,
    TypeCapteur,
)
from app.models.mesure import Mesure
from app.models.seuil import Seuil
from app.services.decision_engine import run_decision_engine


def _capteur(id_capteur: int, type_c: TypeCapteur) -> Capteur:
    c = Capteur(
        id_station=1,
        code_capteur=f"C{id_capteur}",
        type_capteur=type_c,
        unite="u",
    )
    c.id_capteur = id_capteur
    return c


def _mesure(id_mesure: int, id_capteur: int, valeur: float, qualite=QualiteMesure.VALIDE) -> Mesure:
    m = Mesure(
        id_lot=1,
        id_capteur=id_capteur,
        valeur=valeur,
        qualite=qualite,
    )
    m.id_mesure = id_mesure
    return m


def _seuil_temp() -> Seuil:
    return Seuil(
        id_bassin=1,
        type_parametre=TypeCapteur.TEMPERATURE,
        avertissement_min=24.0,
        avertissement_max=30.0,
        critique_min=20.0,
        critique_max=34.0,
        unite="°C",
        est_actif=True,
    )


def test_all_nominal_excellent():
    caps = {
        1: _capteur(1, TypeCapteur.TEMPERATURE),
        2: _capteur(2, TypeCapteur.PH),
    }
    mesures = [
        _mesure(1, 1, 27.0),
        _mesure(2, 2, 7.0),
    ]
    seuils = [
        _seuil_temp(),
        Seuil(
            id_bassin=1,
            type_parametre=TypeCapteur.PH,
            avertissement_min=6.5,
            avertissement_max=8.5,
            critique_min=5.5,
            critique_max=9.5,
            unite="pH",
            est_actif=True,
        ),
    ]
    result = run_decision_engine(
        id_bassin=1, mesures=mesures, capteurs_by_id=caps, seuils=seuils
    )
    assert float(result.score_ibt) == 100.0
    assert result.etat == EtatBienEtre.EXCELLENT
    assert result.alertes == []


def test_warning_temperature():
    caps = {1: _capteur(1, TypeCapteur.TEMPERATURE)}
    mesures = [_mesure(1, 1, 31.5)]
    result = run_decision_engine(
        id_bassin=1,
        mesures=mesures,
        capteurs_by_id=caps,
        seuils=[_seuil_temp()],
    )
    assert float(result.score_ibt) == 85.0
    assert result.etat == EtatBienEtre.EXCELLENT
    assert len(result.alertes) == 1
    assert result.alertes[0].gravite == GraviteAlerte.AVERTISSEMENT
    assert len(result.recommandations) >= 1


def test_critical_temperature():
    caps = {1: _capteur(1, TypeCapteur.TEMPERATURE)}
    mesures = [_mesure(1, 1, 36.0)]
    result = run_decision_engine(
        id_bassin=1,
        mesures=mesures,
        capteurs_by_id=caps,
        seuils=[_seuil_temp()],
    )
    assert float(result.score_ibt) == 65.0
    assert result.etat == EtatBienEtre.A_SURVEILLER
    assert any(a.gravite == GraviteAlerte.CRITIQUE for a in result.alertes)


def test_invalid_measure_penalty():
    caps = {1: _capteur(1, TypeCapteur.TEMPERATURE)}
    mesures = [_mesure(1, 1, 0.0, qualite=QualiteMesure.INVALIDE)]
    result = run_decision_engine(
        id_bassin=1,
        mesures=mesures,
        capteurs_by_id=caps,
        seuils=[_seuil_temp()],
    )
    assert float(result.score_ibt) == 90.0
    assert any(a.type_alerte == "MESURE_INVALIDE" for a in result.alertes)


def test_no_seuil_no_alert_but_reco():
    caps = {1: _capteur(1, TypeCapteur.OXYGENE_DISSOUS)}
    mesures = [_mesure(1, 1, 5.0)]
    result = run_decision_engine(
        id_bassin=1, mesures=mesures, capteurs_by_id=caps, seuils=[]
    )
    assert float(result.score_ibt) == 100.0
    assert result.alertes == []
    assert any("seuils" in r.message.lower() for r in result.recommandations)


def test_ibt_critique_global_alert():
    caps = {
        1: _capteur(1, TypeCapteur.TEMPERATURE),
        2: _capteur(2, TypeCapteur.PH),
        3: _capteur(3, TypeCapteur.OXYGENE_DISSOUS),
    }
    mesures = [
        _mesure(1, 1, 40.0),
        _mesure(2, 2, 3.0),
        _mesure(3, 3, 0.5),
    ]
    seuils = [
        _seuil_temp(),
        Seuil(
            id_bassin=1,
            type_parametre=TypeCapteur.PH,
            avertissement_min=6.5,
            avertissement_max=8.5,
            critique_min=5.5,
            critique_max=9.0,
            unite="pH",
            est_actif=True,
        ),
        Seuil(
            id_bassin=1,
            type_parametre=TypeCapteur.OXYGENE_DISSOUS,
            avertissement_min=3.0,
            avertissement_max=10.0,
            critique_min=2.0,
            critique_max=12.0,
            unite="mg/L",
            est_actif=True,
        ),
    ]
    result = run_decision_engine(
        id_bassin=1, mesures=mesures, capteurs_by_id=caps, seuils=seuils
    )
    assert result.etat == EtatBienEtre.CRITIQUE
    assert float(result.score_ibt) <= 45
    assert any(a.type_alerte == "IBT_CRITIQUE" for a in result.alertes)
