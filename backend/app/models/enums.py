"""Python enums mirroring MySQL ENUM columns."""

from enum import Enum


class RolePlateforme(str, Enum):
    """Rôle global plateforme (distinct du RBAC exploitation)."""

    CLIENT = "CLIENT"
    TECHNICIEN_AQUASILURE = "TECHNICIEN_AQUASILURE"


class RoleMembre(str, Enum):
    """Rôle métier dans une exploitation (clients uniquement)."""

    PROPRIETAIRE = "PROPRIETAIRE"
    GESTIONNAIRE = "GESTIONNAIRE"
    OBSERVATEUR = "OBSERVATEUR"
    # Conservé pour compatibilité données existantes ; traité comme GESTIONNAIRE côté droits
    TECHNICIEN = "TECHNICIEN"


class StatutBassin(str, Enum):
    ACTIF = "ACTIF"
    MAINTENANCE = "MAINTENANCE"
    INACTIF = "INACTIF"


class StatutStation(str, Enum):
    EN_LIGNE = "EN_LIGNE"
    HORS_LIGNE = "HORS_LIGNE"
    MAINTENANCE = "MAINTENANCE"
    DESACTIVEE = "DESACTIVEE"


class TypeCapteur(str, Enum):
    TEMPERATURE = "TEMPERATURE"
    PH = "PH"
    TURBIDITE = "TURBIDITE"
    OXYGENE_DISSOUS = "OXYGENE_DISSOUS"
    NIVEAU_EAU = "NIVEAU_EAU"
    NIVEAU_ALIMENT = "NIVEAU_ALIMENT"


class StatutCapteur(str, Enum):
    ACTIF = "ACTIF"
    DEFAILLANT = "DEFAILLANT"
    MAINTENANCE = "MAINTENANCE"
    DESACTIVE = "DESACTIVE"


class StatutLot(str, Enum):
    RECU = "RECU"
    TRAITE = "TRAITE"
    PARTIEL = "PARTIEL"
    REJETE = "REJETE"


class QualiteMesure(str, Enum):
    VALIDE = "VALIDE"
    SUSPECTE = "SUSPECTE"
    INVALIDE = "INVALIDE"


class ModeNourrissage(str, Enum):
    AUTOMATIQUE = "AUTOMATIQUE"
    PROGRAMME = "PROGRAMME"
    MANUEL = "MANUEL"


class StatutNourrissage(str, Enum):
    EN_ATTENTE = "EN_ATTENTE"
    EN_COURS = "EN_COURS"
    REUSSI = "REUSSI"
    ECHEC = "ECHEC"
    ANNULE = "ANNULE"


class EtatBienEtre(str, Enum):
    EXCELLENT = "EXCELLENT"
    BON = "BON"
    A_SURVEILLER = "A_SURVEILLER"
    CRITIQUE = "CRITIQUE"


class CategorieRecommandation(str, Enum):
    QUALITE_EAU = "QUALITE_EAU"
    NOURRISSAGE = "NOURRISSAGE"
    NIVEAU_EAU = "NIVEAU_EAU"
    MAINTENANCE = "MAINTENANCE"
    SURVEILLANCE = "SURVEILLANCE"


class PrioriteRecommandation(str, Enum):
    FAIBLE = "FAIBLE"
    MOYENNE = "MOYENNE"
    ELEVEE = "ELEVEE"
    CRITIQUE = "CRITIQUE"


class StatutRecommandation(str, Enum):
    NOUVELLE = "NOUVELLE"
    LUE = "LUE"
    APPLIQUEE = "APPLIQUEE"
    IGNOREE = "IGNOREE"


class GraviteAlerte(str, Enum):
    INFORMATION = "INFORMATION"
    AVERTISSEMENT = "AVERTISSEMENT"
    CRITIQUE = "CRITIQUE"


class StatutAlerte(str, Enum):
    OUVERTE = "OUVERTE"
    PRISE_EN_COMPTE = "PRISE_EN_COMPTE"
    RESOLUE = "RESOLUE"


class NiveauJournal(str, Enum):
    INFO = "INFO"
    AVERTISSEMENT = "AVERTISSEMENT"
    ERREUR = "ERREUR"
    CRITIQUE = "CRITIQUE"


class StatutInvitationStation(str, Enum):
    EN_ATTENTE = "EN_ATTENTE"
    UTILISE = "UTILISE"
    EXPIRE = "EXPIRE"
    ANNULE = "ANNULE"
