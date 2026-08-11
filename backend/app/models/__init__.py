"""SQLAlchemy ORM models — aquasilure_db v1.2 + supervision v1.3."""

from app.models.utilisateur import Utilisateur
from app.models.exploitation import Exploitation
from app.models.membre_exploitation import MembreExploitation
from app.models.site import Site
from app.models.bassin import Bassin
from app.models.station import Station
from app.models.capteur import Capteur
from app.models.lot_acquisition import LotAcquisition
from app.models.mesure import Mesure
from app.models.seuil import Seuil
from app.models.nourrissage import Nourrissage
from app.models.analyse_bien_etre import AnalyseBienEtre
from app.models.recommandation import Recommandation
from app.models.alerte import Alerte
from app.models.journal_station import JournalStation
from app.models.journal_audit import JournalAudit
from app.models.notification import Notification
from app.models.invitation_station import InvitationStation
from app.models.calibration_capteur import CalibrationCapteur
from app.models.intervention import InterventionMaintenance
from app.models.evenement import Evenement
from app.models.referentiel import (
    Espece,
    TypeParametre,
    ParametreReference,
    ConfigurationBassin,
    ConfigurationBassinParametre,
    HistoriqueConfiguration,
)
from app.models.installation_iot import (
    InstallationTechnique,
    StationConfiguration,
    ConfigurationDeployment,
    HeartbeatStation,
)

__all__ = [
    "Utilisateur",
    "Exploitation",
    "MembreExploitation",
    "Site",
    "Bassin",
    "Station",
    "Capteur",
    "LotAcquisition",
    "Mesure",
    "Seuil",
    "Nourrissage",
    "AnalyseBienEtre",
    "Recommandation",
    "Alerte",
    "JournalStation",
    "JournalAudit",
    "Notification",
    "InvitationStation",
    "CalibrationCapteur",
    "InterventionMaintenance",
    "Evenement",
    "Espece",
    "TypeParametre",
    "ParametreReference",
    "ConfigurationBassin",
    "ConfigurationBassinParametre",
    "HistoriqueConfiguration",
    "InstallationTechnique",
    "StationConfiguration",
    "ConfigurationDeployment",
    "HeartbeatStation",
]
