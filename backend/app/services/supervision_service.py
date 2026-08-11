"""Services de supervision Bassin / Station / Capteur pour le frontend F7–F9."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Sequence

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import NotFoundError
from app.models.alerte import Alerte
from app.models.analyse_bien_etre import AnalyseBienEtre
from app.models.bassin import Bassin
from app.models.calibration_capteur import CalibrationCapteur
from app.models.capteur import Capteur
from app.models.enums import NiveauJournal, StatutAlerte, StatutCapteur, StatutStation
from app.models.evenement import Evenement
from app.models.exploitation import Exploitation
from app.models.journal_station import JournalStation
from app.models.lot_acquisition import LotAcquisition
from app.models.mesure import Mesure
from app.models.recommandation import Recommandation
from app.models.seuil import Seuil
from app.models.site import Site
from app.models.station import Station
from app.models.utilisateur import Utilisateur
from app.schemas.supervision import (
    AlerteLiteDTO,
    BassinSupervisionDTO,
    CapteurFiabiliteDTO,
    CapteurSupervisionDTO,
    EvenementDTO,
    HealthScoreDTO,
    MesureCarteDTO,
    RecommandationLiteDTO,
    SeriePointDTO,
    StationSupervisionDTO,
)
from app.services.authorization_service import AuthorizationService
from app.services.health_scoring import (
    bassin_health_score,
    capteur_health_score,
    station_health_score,
)
from app.utils.codes import libelle_capteur


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _age_sec(dt: Optional[datetime]) -> Optional[float]:
    if dt is None:
        return None
    return max(0.0, (_now() - dt).total_seconds())


class SupervisionService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.authz = AuthorizationService(session)

    # ------------------------------------------------------------------
    # Bassin F7
    # ------------------------------------------------------------------

    async def bassin_supervision(
        self, user: Utilisateur, id_bassin: int
    ) -> BassinSupervisionDTO:
        bassin = await self._get_bassin(id_bassin)
        await self.authz.can_read(user, bassin.id_exploitation)

        exp = await self.session.get(Exploitation, bassin.id_exploitation)
        site = await self.session.get(Site, bassin.id_site) if bassin.id_site else None

        stations = list(
            (
                await self.session.execute(
                    select(Station)
                    .options(selectinload(Station.capteurs))
                    .where(Station.id_bassin == id_bassin)
                )
            )
            .scalars()
            .all()
        )
        capteurs: List[Capteur] = []
        for s in stations:
            capteurs.extend(list(s.capteurs or []))

        seuils = list(
            (
                await self.session.execute(
                    select(Seuil).where(Seuil.id_bassin == id_bassin, Seuil.est_actif.is_(True))
                )
            )
            .scalars()
            .all()
        )
        seuil_map = {s.type_parametre: s for s in seuils}

        # Dernière analyse IBT
        analyse = (
            await self.session.execute(
                select(AnalyseBienEtre)
                .options(selectinload(AnalyseBienEtre.recommandations))
                .where(AnalyseBienEtre.id_bassin == id_bassin)
                .order_by(AnalyseBienEtre.date_analyse.desc())
                .limit(1)
            )
        ).scalar_one_or_none()

        mesures_cartes, last_mesure_at = await self._cartes_mesures(capteurs, seuil_map)
        cap_fiab = await self._capteurs_fiabilite(capteurs)

        alertes_rows = list(
            (
                await self.session.execute(
                    select(Alerte)
                    .where(
                        Alerte.id_bassin == id_bassin,
                        Alerte.statut.in_(
                            [StatutAlerte.OUVERTE, StatutAlerte.PRISE_EN_COMPTE]
                        ),
                    )
                    .order_by(Alerte.date_creation.desc())
                    .limit(20)
                )
            )
            .scalars()
            .all()
        )
        alertes = [
            AlerteLiteDTO(
                id_alerte=a.id_alerte,
                gravite=a.gravite,
                titre=a.titre,
                message=a.message,
                type_alerte=a.type_alerte,
                valeur_detectee=a.valeur_detectee,
                statut=a.statut,
                date_creation=a.date_creation,
            )
            for a in alertes_rows
        ]

        recos: List[RecommandationLiteDTO] = []
        analyse_ia = None
        if analyse:
            for r in analyse.recommandations or []:
                recos.append(
                    RecommandationLiteDTO(
                        id_recommandation=r.id_recommandation,
                        priorite=r.priorite,
                        categorie=r.categorie.value if hasattr(r.categorie, "value") else str(r.categorie),
                        message=r.message,
                        confiance=float(r.confiance) if r.confiance is not None else None,
                        benefice_attendu=r.benefice_attendu,
                        delai_recommande=r.delai_recommande,
                        statut=r.statut.value if hasattr(r.statut, "value") else str(r.statut),
                    )
                )
            if recos:
                analyse_ia = " ".join(x.message for x in recos[:3])
            else:
                analyse_ia = (
                    f"IBT={float(analyse.score_ibt):.1f} — état {analyse.etat.value}. "
                    "Aucun écart critique détecté sur le dernier lot."
                )

        health = bassin_health_score(
            score_ibt=float(analyse.score_ibt) if analyse else None,
            etat=analyse.etat if analyse else None,
            nb_capteurs=len(capteurs),
            nb_capteurs_actifs=sum(
                1 for c in capteurs if c.statut == StatutCapteur.ACTIF
            ),
            nb_stations=len(stations),
            nb_stations_en_ligne=sum(
                1 for s in stations if s.statut == StatutStation.EN_LIGNE
            ),
            alertes_ouvertes=len(alertes_rows),
            alertes_critiques=sum(
                1
                for a in alertes_rows
                if getattr(a.gravite, "value", str(a.gravite)) == "CRITIQUE"
            ),
            derniere_mesure_age_sec=_age_sec(last_mesure_at),
        )

        last_sync = None
        for s in stations:
            if s.derniere_activite and (
                last_sync is None or s.derniere_activite > last_sync
            ):
                last_sync = s.derniere_activite

        timeline = await self._timeline_bassin(id_bassin, limit=30)

        etat_general = health.label
        if any(getattr(a.gravite, "value", "") == "CRITIQUE" for a in alertes_rows):
            etat_general = "Critique"
        elif alertes_rows:
            etat_general = "A surveiller"

        return BassinSupervisionDTO(
            id_bassin=bassin.id_bassin,
            nom=bassin.nom,
            code_bassin=bassin.code_bassin,
            type_bassin=bassin.type_bassin,
            espece=bassin.espece,
            statut=bassin.statut,
            statut_operationnel=bassin.statut_operationnel,
            id_exploitation=bassin.id_exploitation,
            nom_exploitation=exp.nom if exp else None,
            id_site=bassin.id_site,
            nom_site=site.nom if site else None,
            volume_m3=bassin.volume_m3,
            profondeur_m=bassin.profondeur_m,
            superficie_m2=bassin.superficie_m2,
            capacite_poissons=bassin.capacite_poissons,
            nombre_poissons=bassin.nombre_poissons,
            date_mise_en_service=bassin.date_mise_en_service,
            etat_general=etat_general,
            health=HealthScoreDTO(
                score=health.score, label=health.label, details=health.details
            ),
            ibt=float(analyse.score_ibt) if analyse else None,
            ibt_etat=analyse.etat if analyse else None,
            ibt_date=analyse.date_analyse if analyse else None,
            derniere_mesure_at=last_mesure_at,
            derniere_sync_station_at=last_sync,
            mesures=mesures_cartes,
            capteurs=cap_fiab,
            alertes=alertes,
            recommandations=recos,
            analyse_ia=analyse_ia,
            timeline=timeline,
            stations_resume=[
                {
                    "id_station": s.id_station,
                    "nom": s.nom,
                    "statut": s.statut.value,
                    "en_ligne": s.statut == StatutStation.EN_LIGNE,
                    "derniere_activite": s.derniere_activite.isoformat()
                    if s.derniere_activite
                    else None,
                    "firmware": s.version_firmware,
                }
                for s in stations
            ],
        )

    async def bassin_series(
        self,
        user: Utilisateur,
        id_bassin: int,
        *,
        type_capteur: Optional[str] = None,
        hours: int = 24,
        limit: int = 500,
    ) -> List[SeriePointDTO]:
        bassin = await self._get_bassin(id_bassin)
        await self.authz.can_read(user, bassin.id_exploitation)
        since = _now() - timedelta(hours=hours)
        stmt = (
            select(
                LotAcquisition.date_mesure,
                Mesure.valeur,
                Capteur.type_capteur,
                Capteur.code_capteur,
                Mesure.qualite,
            )
            .join(Capteur, Capteur.id_capteur == Mesure.id_capteur)
            .join(Station, Station.id_station == Capteur.id_station)
            .join(LotAcquisition, LotAcquisition.id_lot == Mesure.id_lot)
            .where(Station.id_bassin == id_bassin, LotAcquisition.date_mesure >= since)
            .order_by(LotAcquisition.date_mesure.asc())
            .limit(limit)
        )
        if type_capteur:
            stmt = stmt.where(Capteur.type_capteur == type_capteur)
        rows = (await self.session.execute(stmt)).all()
        return [
            SeriePointDTO(
                date_mesure=r.date_mesure,
                valeur=float(r.valeur),
                type_capteur=r.type_capteur.value
                if hasattr(r.type_capteur, "value")
                else str(r.type_capteur),
                code_capteur=r.code_capteur,
                qualite=r.qualite.value if hasattr(r.qualite, "value") else str(r.qualite),
            )
            for r in rows
        ]

    async def bassin_timeline(
        self, user: Utilisateur, id_bassin: int, limit: int = 50
    ) -> List[EvenementDTO]:
        bassin = await self._get_bassin(id_bassin)
        await self.authz.can_read(user, bassin.id_exploitation)
        return await self._timeline_bassin(id_bassin, limit=limit)

    # ------------------------------------------------------------------
    # Station F8
    # ------------------------------------------------------------------

    async def station_supervision(
        self, user: Utilisateur, id_station: int
    ) -> StationSupervisionDTO:
        station = await self._get_station(id_station)
        bassin = await self._get_bassin(station.id_bassin)
        # lecture métier OU technicien plateforme
        await self.authz.can_read(user, bassin.id_exploitation)

        caps = list(
            (
                await self.session.execute(
                    select(Capteur).where(Capteur.id_station == id_station)
                )
            )
            .scalars()
            .all()
        )
        health = station_health_score(
            statut=station.statut,
            derniere_activite=station.derniere_activite,
            rssi_wifi=station.rssi_wifi,
            batterie_pct=float(station.batterie_pct)
            if station.batterie_pct is not None
            else None,
            nb_capteurs=len(caps),
            nb_capteurs_actifs=sum(1 for c in caps if c.statut == StatutCapteur.ACTIF),
            nb_redemarrages=station.nb_redemarrages or 0,
        )

        flux = await self._flux_station(id_station, limit=30)
        journaux = list(
            (
                await self.session.execute(
                    select(JournalStation)
                    .where(JournalStation.id_station == id_station)
                    .order_by(JournalStation.date_creation.desc())
                    .limit(30)
                )
            )
            .scalars()
            .all()
        )
        timeline = await self._timeline_station(id_station, limit=30)

        return StationSupervisionDTO(
            id_station=station.id_station,
            nom=station.nom,
            identifiant_station=station.identifiant_station,
            numero_serie=station.numero_serie,
            adresse_mac=station.adresse_mac,
            id_bassin=station.id_bassin,
            nom_bassin=bassin.nom,
            statut=station.statut,
            health=HealthScoreDTO(
                score=health.score, label=health.label, details=health.details
            ),
            version_firmware=station.version_firmware,
            derniere_activite=station.derniere_activite,
            rssi_wifi=station.rssi_wifi,
            batterie_pct=float(station.batterie_pct)
            if station.batterie_pct is not None
            else None,
            tension_v=float(station.tension_v) if station.tension_v is not None else None,
            uptime_secondes=station.uptime_secondes,
            ssid=station.ssid,
            ip_locale=station.ip_locale,
            nb_redemarrages=station.nb_redemarrages or 0,
            date_installation=station.date_installation,
            date_derniere_maintenance=station.date_derniere_maintenance,
            capteurs=[
                {
                    "id_capteur": c.id_capteur,
                    "code_capteur": c.code_capteur,
                    "libelle": libelle_capteur(c.type_capteur.value),
                    "type_capteur": c.type_capteur.value,
                    "gpio": c.gpio,
                    "statut": c.statut.value,
                    "unite": c.unite,
                    "modele": c.modele,
                    "date_calibrage": c.date_calibrage.isoformat()
                    if c.date_calibrage
                    else None,
                }
                for c in caps
            ],
            flux_recent=flux,
            journaux=[
                {
                    "id_journal": j.id_journal,
                    "niveau": j.niveau.value if hasattr(j.niveau, "value") else str(j.niveau),
                    "type_evenement": j.type_evenement,
                    "message": j.message,
                    "date_creation": j.date_creation.isoformat()
                    if j.date_creation
                    else None,
                }
                for j in journaux
            ],
            timeline=timeline,
        )

    # ------------------------------------------------------------------
    # Capteur F9
    # ------------------------------------------------------------------

    async def capteur_supervision(
        self, user: Utilisateur, id_capteur: int, *, hours: int = 24
    ) -> CapteurSupervisionDTO:
        cap = await self.session.get(Capteur, id_capteur)
        if cap is None:
            raise NotFoundError("Capteur introuvable")
        station = await self._get_station(cap.id_station)
        bassin = await self._get_bassin(station.id_bassin)
        await self.authz.can_read(user, bassin.id_exploitation)

        since = _now() - timedelta(hours=hours)
        serie_rows = (
            await self.session.execute(
                select(LotAcquisition.date_mesure, Mesure.valeur, Mesure.qualite)
                .join(LotAcquisition, LotAcquisition.id_lot == Mesure.id_lot)
                .where(Mesure.id_capteur == id_capteur, LotAcquisition.date_mesure >= since)
                .order_by(LotAcquisition.date_mesure.asc())
                .limit(500)
            )
        ).all()
        valeurs = [float(r.valeur) for r in serie_rows]
        last_date = serie_rows[-1].date_mesure if serie_rows else None
        last_val = float(serie_rows[-1].valeur) if serie_rows else None

        health = capteur_health_score(
            statut=cap.statut,
            derniere_mesure_age_sec=_age_sec(last_date),
            date_calibrage=cap.date_calibrage,
            date_prochaine_calibration=cap.date_prochaine_calibration,
            valeurs_recentes=valeurs[-20:] if valeurs else None,
        )

        anomalies: List[str] = []
        if health.details.get("anomalie") == "valeur_figee":
            anomalies.append(
                "Suspicion de capteur bloqué : valeur identique sur plusieurs lectures."
            )
        if health.details.get("calibration") == "en_retard":
            anomalies.append("Calibration en retard.")
        if cap.statut == StatutCapteur.DEFAILLANT:
            anomalies.append("Capteur marqué défaillant.")

        calibs = list(
            (
                await self.session.execute(
                    select(CalibrationCapteur)
                    .where(CalibrationCapteur.id_capteur == id_capteur)
                    .order_by(CalibrationCapteur.date_calibration.desc())
                    .limit(20)
                )
            )
            .scalars()
            .all()
        )

        # performances simples
        total = len(serie_rows)
        invalides = sum(
            1
            for r in serie_rows
            if (r.qualite.value if hasattr(r.qualite, "value") else str(r.qualite))
            == "INVALIDE"
        )
        perfs = {
            "nb_mesures_periode": total,
            "nb_invalides": invalides,
            "taux_valide_pct": round(100.0 * (total - invalides) / total, 2)
            if total
            else None,
            "periode_heures": hours,
        }

        timeline = await self._timeline_capteur(id_capteur, limit=30)

        return CapteurSupervisionDTO(
            id_capteur=cap.id_capteur,
            code_capteur=cap.code_capteur,
            libelle=libelle_capteur(cap.type_capteur.value),
            type_capteur=cap.type_capteur,
            unite=cap.unite,
            statut=cap.statut,
            health=HealthScoreDTO(
                score=health.score, label=health.label, details=health.details
            ),
            modele=cap.modele,
            fabricant=cap.fabricant,
            numero_serie=cap.numero_serie,
            gpio=cap.gpio,
            id_station=station.id_station,
            nom_station=station.nom,
            id_bassin=bassin.id_bassin,
            nom_bassin=bassin.nom,
            valeur_actuelle=last_val,
            date_mesure=last_date,
            date_calibrage=cap.date_calibrage,
            date_prochaine_calibration=cap.date_prochaine_calibration,
            id_capteur_remplace=cap.id_capteur_remplace,
            serie=[
                {
                    "date_mesure": r.date_mesure.isoformat(),
                    "valeur": float(r.valeur),
                    "qualite": r.qualite.value
                    if hasattr(r.qualite, "value")
                    else str(r.qualite),
                }
                for r in serie_rows
            ],
            calibrations=[
                {
                    "id_calibration": c.id_calibration,
                    "methode": c.methode,
                    "resultat": c.resultat,
                    "notes": c.notes,
                    "date_calibration": c.date_calibration.isoformat()
                    if c.date_calibration
                    else None,
                    "date_prochaine": c.date_prochaine.isoformat()
                    if c.date_prochaine
                    else None,
                }
                for c in calibs
            ],
            performances=perfs,
            anomalies=anomalies,
            timeline=timeline,
        )

    # ------------------------------------------------------------------
    # helpers
    # ------------------------------------------------------------------

    async def _get_bassin(self, id_bassin: int) -> Bassin:
        b = await self.session.get(Bassin, id_bassin)
        if b is None:
            raise NotFoundError("Bassin introuvable")
        return b

    async def _get_station(self, id_station: int) -> Station:
        s = await self.session.get(Station, id_station)
        if s is None:
            raise NotFoundError("Station introuvable")
        return s

    async def _last_two_mesures(
        self, id_capteur: int
    ) -> List[tuple[float, datetime]]:
        rows = (
            await self.session.execute(
                select(Mesure.valeur, LotAcquisition.date_mesure)
                .join(LotAcquisition, LotAcquisition.id_lot == Mesure.id_lot)
                .where(Mesure.id_capteur == id_capteur)
                .order_by(LotAcquisition.date_mesure.desc())
                .limit(2)
            )
        ).all()
        return [(float(r.valeur), r.date_mesure) for r in rows]

    def _statut_seuil(self, valeur: Optional[float], seuil: Optional[Seuil]) -> str:
        if valeur is None or seuil is None or not seuil.est_actif:
            return "INCONNU"
        if seuil.critique_min is not None and valeur < seuil.critique_min:
            return "CRITIQUE"
        if seuil.critique_max is not None and valeur > seuil.critique_max:
            return "CRITIQUE"
        if seuil.avertissement_min is not None and valeur < seuil.avertissement_min:
            return "AVERTISSEMENT"
        if seuil.avertissement_max is not None and valeur > seuil.avertissement_max:
            return "AVERTISSEMENT"
        return "NORMAL"

    async def _cartes_mesures(
        self, capteurs: Sequence[Capteur], seuil_map: Dict
    ) -> tuple[List[MesureCarteDTO], Optional[datetime]]:
        # one card per type (first active capteur of type)
        by_type: Dict[Any, Capteur] = {}
        for c in capteurs:
            if c.type_capteur not in by_type:
                by_type[c.type_capteur] = c

        cartes: List[MesureCarteDTO] = []
        last_at: Optional[datetime] = None
        for t, c in by_type.items():
            pair = await self._last_two_mesures(c.id_capteur)
            val = pair[0][0] if pair else None
            dt = pair[0][1] if pair else None
            prev = pair[1][0] if len(pair) > 1 else None
            if dt and (last_at is None or dt > last_at):
                last_at = dt
            var = None
            if val is not None and prev is not None:
                var = round(val - prev, 4)
            cartes.append(
                MesureCarteDTO(
                    type_capteur=t,
                    libelle=libelle_capteur(t.value),
                    unite=c.unite,
                    valeur=val,
                    valeur_precedente=prev,
                    variation=var,
                    statut_seuil=self._statut_seuil(val, seuil_map.get(t)),
                    date_mesure=dt,
                    id_capteur=c.id_capteur,
                )
            )
        return cartes, last_at

    async def _capteurs_fiabilite(
        self, capteurs: Sequence[Capteur]
    ) -> List[CapteurFiabiliteDTO]:
        out: List[CapteurFiabiliteDTO] = []
        for c in capteurs:
            pair = await self._last_two_mesures(c.id_capteur)
            dt = pair[0][1] if pair else None
            val = pair[0][0] if pair else None
            # recent values for freeze detection
            recent = (
                await self.session.execute(
                    select(Mesure.valeur)
                    .where(Mesure.id_capteur == c.id_capteur)
                    .order_by(Mesure.id_mesure.desc())
                    .limit(8)
                )
            ).scalars().all()
            h = capteur_health_score(
                statut=c.statut,
                derniere_mesure_age_sec=_age_sec(dt),
                date_calibrage=c.date_calibrage,
                date_prochaine_calibration=c.date_prochaine_calibration,
                valeurs_recentes=[float(x) for x in recent] if recent else None,
            )
            out.append(
                CapteurFiabiliteDTO(
                    id_capteur=c.id_capteur,
                    libelle=libelle_capteur(c.type_capteur.value),
                    type_capteur=c.type_capteur,
                    statut=c.statut,
                    health=HealthScoreDTO(
                        score=h.score, label=h.label, details=h.details
                    ),
                    derniere_mesure=val,
                    date_derniere_mesure=dt,
                    date_calibrage=c.date_calibrage,
                )
            )
        return out

    async def _flux_station(self, id_station: int, limit: int = 30) -> List[dict]:
        rows = (
            await self.session.execute(
                select(
                    LotAcquisition.date_mesure,
                    Capteur.type_capteur,
                    Capteur.code_capteur,
                    Mesure.valeur,
                    Capteur.unite,
                )
                .join(Mesure, Mesure.id_lot == LotAcquisition.id_lot)
                .join(Capteur, Capteur.id_capteur == Mesure.id_capteur)
                .where(LotAcquisition.id_station == id_station)
                .order_by(LotAcquisition.date_mesure.desc())
                .limit(limit)
            )
        ).all()
        return [
            {
                "date_mesure": r.date_mesure.isoformat() if r.date_mesure else None,
                "type_capteur": r.type_capteur.value
                if hasattr(r.type_capteur, "value")
                else str(r.type_capteur),
                "libelle": libelle_capteur(
                    r.type_capteur.value
                    if hasattr(r.type_capteur, "value")
                    else str(r.type_capteur)
                ),
                "code_capteur": r.code_capteur,
                "valeur": float(r.valeur),
                "unite": r.unite,
            }
            for r in rows
        ]

    async def _timeline_bassin(self, id_bassin: int, limit: int = 30) -> List[EvenementDTO]:
        # Prefer evenements table; fallback compose from alertes
        evts = list(
            (
                await self.session.execute(
                    select(Evenement)
                    .where(Evenement.id_bassin == id_bassin)
                    .order_by(Evenement.date_evenement.desc())
                    .limit(limit)
                )
            )
            .scalars()
            .all()
        )
        if evts:
            return [
                EvenementDTO(
                    id_evenement=e.id_evenement,
                    type_evenement=e.type_evenement,
                    niveau=e.niveau.value if hasattr(e.niveau, "value") else str(e.niveau),
                    titre=e.titre,
                    message=e.message,
                    date_evenement=e.date_evenement,
                    id_station=e.id_station,
                    id_capteur=e.id_capteur,
                )
                for e in evts
            ]

        alertes = list(
            (
                await self.session.execute(
                    select(Alerte)
                    .where(Alerte.id_bassin == id_bassin)
                    .order_by(Alerte.date_creation.desc())
                    .limit(limit)
                )
            )
            .scalars()
            .all()
        )
        return [
            EvenementDTO(
                type_evenement="ALERTE",
                niveau=a.gravite.value if hasattr(a.gravite, "value") else str(a.gravite),
                titre=a.titre,
                message=a.message,
                date_evenement=a.date_creation,
                id_capteur=a.id_capteur,
            )
            for a in alertes
        ]

    async def _timeline_station(
        self, id_station: int, limit: int = 30
    ) -> List[EvenementDTO]:
        evts = list(
            (
                await self.session.execute(
                    select(Evenement)
                    .where(Evenement.id_station == id_station)
                    .order_by(Evenement.date_evenement.desc())
                    .limit(limit)
                )
            )
            .scalars()
            .all()
        )
        if evts:
            return [
                EvenementDTO(
                    id_evenement=e.id_evenement,
                    type_evenement=e.type_evenement,
                    niveau=e.niveau.value if hasattr(e.niveau, "value") else str(e.niveau),
                    titre=e.titre,
                    message=e.message,
                    date_evenement=e.date_evenement,
                    id_station=e.id_station,
                    id_capteur=e.id_capteur,
                )
                for e in evts
            ]
        journaux = list(
            (
                await self.session.execute(
                    select(JournalStation)
                    .where(JournalStation.id_station == id_station)
                    .order_by(JournalStation.date_creation.desc())
                    .limit(limit)
                )
            )
            .scalars()
            .all()
        )
        return [
            EvenementDTO(
                type_evenement=j.type_evenement,
                niveau=j.niveau.value if hasattr(j.niveau, "value") else str(j.niveau),
                titre=j.type_evenement,
                message=j.message,
                date_evenement=j.date_creation,
                id_station=id_station,
            )
            for j in journaux
        ]

    async def _timeline_capteur(
        self, id_capteur: int, limit: int = 30
    ) -> List[EvenementDTO]:
        evts = list(
            (
                await self.session.execute(
                    select(Evenement)
                    .where(Evenement.id_capteur == id_capteur)
                    .order_by(Evenement.date_evenement.desc())
                    .limit(limit)
                )
            )
            .scalars()
            .all()
        )
        return [
            EvenementDTO(
                id_evenement=e.id_evenement,
                type_evenement=e.type_evenement,
                niveau=e.niveau.value if hasattr(e.niveau, "value") else str(e.niveau),
                titre=e.titre,
                message=e.message,
                date_evenement=e.date_evenement,
                id_station=e.id_station,
                id_capteur=e.id_capteur,
            )
            for e in evts
        ]

    async def record_event(
        self,
        *,
        type_evenement: str,
        titre: str,
        message: Optional[str] = None,
        niveau: NiveauJournal = NiveauJournal.INFO,
        id_exploitation: Optional[int] = None,
        id_site: Optional[int] = None,
        id_bassin: Optional[int] = None,
        id_station: Optional[int] = None,
        id_capteur: Optional[int] = None,
    ) -> Evenement:
        ev = Evenement(
            type_evenement=type_evenement[:80],
            titre=titre[:150],
            message=message,
            niveau=niveau,
            id_exploitation=id_exploitation,
            id_site=id_site,
            id_bassin=id_bassin,
            id_station=id_station,
            id_capteur=id_capteur,
        )
        self.session.add(ev)
        await self.session.flush()
        return ev
