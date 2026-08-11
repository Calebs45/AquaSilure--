"""
Aggregate API routers — surfaces :

  Métier (client)     : auth, users, exploitations, sites, bassins, stations,
                        mesures, alertes, analyses, recommandations,
                        notifications, dashboard, invitations, parametres,
                        supervision, rapports, maintenance déclarative
  Technicien          : /tech/* + calibrations
  IoT ESP32           : /iot/*
"""

from fastapi import APIRouter

from app.api.routes import (
    alertes,
    analyses,
    auth,
    bassins,
    capteurs,
    dashboard,
    exploitations,
    health,
    invitations,
    installations,
    iot,
    journaux,
    lots,
    maintenance,
    members,
    mesures,
    notifications,
    nourrissages,
    parametres_bassin,
    rapports,
    recommandations,
    referentiel,
    seuils,
    sites,
    station_esp32,
    stations,
    supervision,
    tech,
    users,
)

api_router = APIRouter()

# --- Socle ---
api_router.include_router(health.router, tags=["Health"])
api_router.include_router(auth.router, prefix="/auth", tags=["Auth"])
api_router.include_router(users.router, prefix="/users", tags=["Users"])
api_router.include_router(
    notifications.router, prefix="/notifications", tags=["Métier — Notifications"]
)

# --- Métier client ---
api_router.include_router(
    exploitations.router, prefix="/exploitations", tags=["Métier — Exploitations"]
)
api_router.include_router(
    members.router,
    prefix="/exploitations/{id_exploitation}/members",
    tags=["Métier — Membres"],
)
api_router.include_router(sites.router, prefix="/sites", tags=["Métier — Sites"])
api_router.include_router(bassins.router, prefix="/bassins", tags=["Métier — Bassins"])
api_router.include_router(
    referentiel.configuration_router, prefix="/bassins", tags=["Métier — Configuration bassin"]
)
api_router.include_router(
    parametres_bassin.router, prefix="/bassins", tags=["Métier — Bassins"]
)
api_router.include_router(referentiel.species_router, prefix="/especes", tags=["Référentiel biologique — Espèces"])
api_router.include_router(referentiel.reference_router, prefix="/referentiel", tags=["Référentiel biologique — Paramètres"])
api_router.include_router(stations.router, prefix="/stations", tags=["Métier — Stations"])
api_router.include_router(capteurs.router, prefix="/capteurs", tags=["Métier — Stations"])
api_router.include_router(
    invitations.router, prefix="/invitations-station", tags=["Métier — Appairage"]
)
api_router.include_router(mesures.router, prefix="/mesures", tags=["Métier — Mesures"])
api_router.include_router(lots.router, prefix="/lots", tags=["Métier — Mesures"])
api_router.include_router(analyses.router, prefix="/analyses", tags=["Métier — Analyses"])
api_router.include_router(
    recommandations.router, prefix="/recommandations", tags=["Métier — Recommandations"]
)
api_router.include_router(alertes.router, prefix="/alertes", tags=["Métier — Alertes"])
api_router.include_router(
    nourrissages.router, prefix="/nourrissages", tags=["Métier — Nourrissages"]
)
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["Métier — Dashboard"])
api_router.include_router(rapports.router, prefix="/rapports", tags=["Métier — Rapports"])
api_router.include_router(
    supervision.router, prefix="/supervision", tags=["Supervision"]
)
api_router.include_router(
    maintenance.router, prefix="/maintenance", tags=["Maintenance"]
)

# --- Déprécié / bloqué (compat) ---
api_router.include_router(seuils.router, prefix="/seuils", tags=["Deprecated"])
api_router.include_router(journaux.router, prefix="/logs", tags=["Deprecated"])
api_router.include_router(station_esp32.router, prefix="/station", tags=["Deprecated"])

# --- Technicien AquaSilure ---
api_router.include_router(tech.router, prefix="/tech", tags=["Technicien AquaSilure"])
api_router.include_router(installations.router, prefix="/tech/installations", tags=["Technicien — Installations"])

# --- IoT ESP32 ---
api_router.include_router(iot.router, prefix="/iot", tags=["IoT — Station"])
