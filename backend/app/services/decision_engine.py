"""
Smart Decision Engine — score IBT (Indice de Bien-être Thermique / global)
et génération d'alertes / recommandations à partir d'un lot de mesures.

Version moteur : 1.0.0

Logique :
  - Pour chaque type de paramètre présent, on évalue la valeur par rapport
    aux seuils actifs du bassin (avertissement / critique).
  - Score de base 100, pénalités progressives.
  - État dérivé du score.
  - Alertes créées si hors plage.
  - Recommandations textuelles selon les écarts.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List, Optional, Sequence, Tuple

from app.models.alerte import Alerte
from app.models.analyse_bien_etre import AnalyseBienEtre
from app.models.capteur import Capteur
from app.models.enums import (
    CategorieRecommandation,
    EtatBienEtre,
    GraviteAlerte,
    PrioriteRecommandation,
    QualiteMesure,
    TypeCapteur,
)
from app.models.mesure import Mesure
from app.models.recommandation import Recommandation
from app.models.seuil import Seuil

ENGINE_VERSION = "1.1.0"

# Unités par défaut (si seuil absent)
DEFAULT_UNITS: Dict[TypeCapteur, str] = {
    TypeCapteur.TEMPERATURE: "°C",
    TypeCapteur.PH: "pH",
    TypeCapteur.TURBIDITE: "NTU",
    TypeCapteur.OXYGENE_DISSOUS: "mg/L",
    TypeCapteur.NIVEAU_EAU: "%",
    TypeCapteur.NIVEAU_ALIMENT: "%",
}

# Mapping type → catégorie de recommandation
TYPE_TO_CATEGORIE: Dict[TypeCapteur, CategorieRecommandation] = {
    TypeCapteur.TEMPERATURE: CategorieRecommandation.QUALITE_EAU,
    TypeCapteur.PH: CategorieRecommandation.QUALITE_EAU,
    TypeCapteur.TURBIDITE: CategorieRecommandation.QUALITE_EAU,
    TypeCapteur.OXYGENE_DISSOUS: CategorieRecommandation.QUALITE_EAU,
    TypeCapteur.NIVEAU_EAU: CategorieRecommandation.NIVEAU_EAU,
    TypeCapteur.NIVEAU_ALIMENT: CategorieRecommandation.NOURRISSAGE,
}


@dataclass
class ParamEvaluation:
    type_parametre: TypeCapteur
    valeur: float
    id_capteur: int
    id_mesure: int
    qualite: QualiteMesure
    niveau: str  # OK | AVERTISSEMENT | CRITIQUE | INVALIDE | SANS_SEUIL
    penalite: float = 0.0
    message: str = ""


@dataclass
class EngineResult:
    score_ibt: Decimal
    etat: EtatBienEtre
    evaluations: List[ParamEvaluation] = field(default_factory=list)
    alertes: List[Alerte] = field(default_factory=list)
    recommandations: List[Recommandation] = field(default_factory=list)
    version_moteur: str = ENGINE_VERSION


def _evaluate_value(valeur: float, seuil: Optional[Seuil]) -> Tuple[str, float, str]:
    """Return (niveau, penalite, message)."""
    if seuil is None or not seuil.est_actif:
        return "SANS_SEUIL", 0.0, "Aucun seuil actif configuré"

    c_min, c_max = seuil.critique_min, seuil.critique_max
    a_min, a_max = seuil.avertissement_min, seuil.avertissement_max

    if c_min is not None and valeur < c_min:
        return (
            "CRITIQUE",
            35.0,
            f"Valeur {valeur} < critique_min {c_min}",
        )
    if c_max is not None and valeur > c_max:
        return (
            "CRITIQUE",
            35.0,
            f"Valeur {valeur} > critique_max {c_max}",
        )
    if a_min is not None and valeur < a_min:
        return (
            "AVERTISSEMENT",
            15.0,
            f"Valeur {valeur} < avertissement_min {a_min}",
        )
    if a_max is not None and valeur > a_max:
        return (
            "AVERTISSEMENT",
            15.0,
            f"Valeur {valeur} > avertissement_max {a_max}",
        )
    return "OK", 0.0, "Dans la plage nominale"


def _score_to_etat(score: float) -> EtatBienEtre:
    if score >= 85:
        return EtatBienEtre.EXCELLENT
    if score >= 70:
        return EtatBienEtre.BON
    if score >= 45:
        return EtatBienEtre.A_SURVEILLER
    return EtatBienEtre.CRITIQUE


def _reco_message(ev: ParamEvaluation) -> str:
    t = ev.type_parametre.value
    if ev.niveau == "CRITIQUE":
        return (
            f"[{t}] Situation critique ({ev.message}). "
            f"Intervention immédiate recommandée sur le bassin."
        )
    if ev.niveau == "AVERTISSEMENT":
        return (
            f"[{t}] Paramètre hors plage d'avertissement ({ev.message}). "
            f"Surveiller et corriger si la tendance se confirme."
        )
    if ev.niveau == "INVALIDE":
        return f"[{t}] Mesure invalide — vérifier le capteur et le calibrage."
    if ev.niveau == "SANS_SEUIL":
        return f"[{t}] Configurer des seuils pour activer la surveillance automatique."
    return f"[{t}] Paramètre nominal."


def run_decision_engine(
    *,
    id_bassin: int,
    mesures: Sequence[Mesure],
    capteurs_by_id: Dict[int, Capteur],
    seuils: Sequence[Seuil],
) -> EngineResult:
    """
    Analyse un ensemble de mesures d'un même lot et produit score, alertes, recos.
    Les objets Alerte / Recommandation sont construits sans id_analyse encore
    (à rattacher après insertion de l'analyse).
    """
    seuil_map: Dict[TypeCapteur, Seuil] = {s.type_parametre: s for s in seuils if s.est_actif}

    evaluations: List[ParamEvaluation] = []
    total_penalty = 0.0
    counted = 0

    for m in mesures:
        capteur = capteurs_by_id.get(m.id_capteur)
        if capteur is None:
            continue

        if m.qualite == QualiteMesure.INVALIDE:
            ev = ParamEvaluation(
                type_parametre=capteur.type_capteur,
                valeur=m.valeur,
                id_capteur=m.id_capteur,
                id_mesure=m.id_mesure,
                qualite=m.qualite,
                niveau="INVALIDE",
                penalite=10.0,
                message="Qualité INVALIDE",
            )
            evaluations.append(ev)
            total_penalty += 10.0
            counted += 1
            continue

        if m.qualite == QualiteMesure.SUSPECTE:
            # half penalty later if also out of range
            quality_extra = 5.0
        else:
            quality_extra = 0.0

        seuil = seuil_map.get(capteur.type_capteur)
        niveau, penalite, msg = _evaluate_value(m.valeur, seuil)
        penalite += quality_extra

        ev = ParamEvaluation(
            type_parametre=capteur.type_capteur,
            valeur=m.valeur,
            id_capteur=m.id_capteur,
            id_mesure=m.id_mesure,
            qualite=m.qualite,
            niveau=niveau,
            penalite=penalite,
            message=msg,
        )
        evaluations.append(ev)
        total_penalty += penalite
        counted += 1

    # Soften if many params: average-ish but keep multi-fault impact
    if counted > 0:
        # Cap total penalty at 100
        raw_score = max(0.0, 100.0 - min(100.0, total_penalty))
    else:
        raw_score = 50.0  # no usable measures

    score = Decimal(str(round(raw_score, 2)))
    etat = _score_to_etat(float(score))

    alertes: List[Alerte] = []
    recommandations: List[Recommandation] = []

    for ev in evaluations:
        if ev.niveau in ("CRITIQUE", "AVERTISSEMENT"):
            gravite = (
                GraviteAlerte.CRITIQUE
                if ev.niveau == "CRITIQUE"
                else GraviteAlerte.AVERTISSEMENT
            )
            priorite = (
                PrioriteRecommandation.CRITIQUE
                if ev.niveau == "CRITIQUE"
                else PrioriteRecommandation.ELEVEE
            )
            titre = f"{ev.type_parametre.value} hors seuil ({ev.niveau})"
            alertes.append(
                Alerte(
                    id_bassin=id_bassin,
                    id_capteur=ev.id_capteur,
                    id_mesure=ev.id_mesure,
                    type_alerte=f"SEUIL_{ev.type_parametre.value}",
                    gravite=gravite,
                    titre=titre[:150],
                    message=ev.message,
                    valeur_detectee=ev.valeur,
                )
            )
            recommandations.append(
                Recommandation(
                    categorie=TYPE_TO_CATEGORIE.get(
                        ev.type_parametre, CategorieRecommandation.SURVEILLANCE
                    ),
                    priorite=priorite,
                    message=_reco_message(ev),
                    confiance=Decimal("96.00") if ev.niveau == "CRITIQUE" else Decimal("88.00"),
                    benefice_attendu="Prévenir une dégradation de la qualité de l'eau",
                    delai_recommande="Immédiat" if ev.niveau == "CRITIQUE" else "Sous 24h",
                )
            )
        elif ev.niveau == "INVALIDE":
            alertes.append(
                Alerte(
                    id_bassin=id_bassin,
                    id_capteur=ev.id_capteur,
                    id_mesure=ev.id_mesure,
                    type_alerte="MESURE_INVALIDE",
                    gravite=GraviteAlerte.AVERTISSEMENT,
                    titre=f"Mesure invalide — {ev.type_parametre.value}",
                    message=ev.message,
                    valeur_detectee=ev.valeur,
                )
            )
            recommandations.append(
                Recommandation(
                    categorie=CategorieRecommandation.MAINTENANCE,
                    priorite=PrioriteRecommandation.MOYENNE,
                    message=_reco_message(ev),
                    confiance=Decimal("80.00"),
                    benefice_attendu="Rétablir la fiabilité des mesures",
                    delai_recommande="Sous 48h",
                )
            )
        elif ev.niveau == "SANS_SEUIL":
            recommandations.append(
                Recommandation(
                    categorie=CategorieRecommandation.SURVEILLANCE,
                    priorite=PrioriteRecommandation.FAIBLE,
                    message=_reco_message(ev),
                    confiance=Decimal("70.00"),
                    benefice_attendu="Activer la surveillance automatique",
                    delai_recommande="Quand possible",
                )
            )

    # Global state alert if critical overall
    if etat == EtatBienEtre.CRITIQUE:
        alertes.append(
            Alerte(
                id_bassin=id_bassin,
                type_alerte="IBT_CRITIQUE",
                gravite=GraviteAlerte.CRITIQUE,
                titre="Indice de bien-être critique",
                message=f"Score IBT={score} — état CRITIQUE. Vérifier immédiatement les paramètres hors seuil.",
                valeur_detectee=float(score),
            )
        )

    return EngineResult(
        score_ibt=score,
        etat=etat,
        evaluations=evaluations,
        alertes=alertes,
        recommandations=recommandations,
    )


def build_analyse(
    *,
    id_bassin: int,
    id_lot: int,
    result: EngineResult,
) -> AnalyseBienEtre:
    return AnalyseBienEtre(
        id_bassin=id_bassin,
        id_lot=id_lot,
        score_ibt=result.score_ibt,
        etat=result.etat,
        version_moteur=result.version_moteur,
    )
