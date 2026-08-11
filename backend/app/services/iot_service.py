"""IoT ingestion pipeline: lot + mesures + decision engine + alertes."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError, ConflictError
from app.models.capteur import Capteur
from app.models.enums import StatutLot, StatutStation
from app.models.lot_acquisition import LotAcquisition
from app.models.mesure import Mesure
from app.models.station import Station
from app.repositories.analyse_repo import AlerteRepository, AnalyseRepository, RecommandationRepository
from app.repositories.mesure_repo import LotRepository, MesureRepository
from app.repositories.seuil_repo import SeuilRepository
from app.repositories.station_repo import CapteurRepository
from app.schemas.iot import LotIngestRequest, LotIngestResponse
from app.services.decision_engine import build_analyse, run_decision_engine
from app.utils.iot_validation import (
    validate_lot_timestamp,
    validate_mesures_count,
    validate_numeric_values,
)


class IoTService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.lots = LotRepository(session)
        self.mesures = MesureRepository(session)
        self.capteurs = CapteurRepository(session)
        self.seuils = SeuilRepository(session)
        self.analyses = AnalyseRepository(session)
        self.alertes = AlerteRepository(session)
        self.recommandations = RecommandationRepository(session)

    async def ingest_lot(
        self, station: Station, payload: LotIngestRequest
    ) -> LotIngestResponse:
        # Payload hardening (size, values, clock skew)
        validate_mesures_count(payload.mesures)
        validate_numeric_values(payload.mesures)
        date_mesure = validate_lot_timestamp(payload.date_mesure)

        identifiant = payload.identifiant_lot.strip()
        if not identifiant or len(identifiant) > 150:
            raise BadRequestError("identifiant_lot invalide")

        # Idempotence: same identifiant_lot → conflict
        existing = await self.lots.get_by_identifiant(identifiant)
        if existing is not None:
            raise ConflictError(
                f"Lot '{identifiant}' déjà reçu (id_lot={existing.id_lot})"
            )

        # Map codes → capteurs de la station
        station_capteurs = await self.capteurs.list_by_station(station.id_station)
        by_code: Dict[str, Capteur] = {c.code_capteur: c for c in station_capteurs}
        by_id: Dict[int, Capteur] = {c.id_capteur: c for c in station_capteurs}

        unknown = [m.code_capteur for m in payload.mesures if m.code_capteur not in by_code]
        if unknown:
            raise BadRequestError(
                f"Codes capteur inconnus pour cette station: {', '.join(unknown)}"
            )

        # Create lot
        lot = LotAcquisition(
            id_station=station.id_station,
            identifiant_lot=identifiant,
            date_mesure=date_mesure,
            statut=StatutLot.RECU,
        )
        lot = await self.lots.add(lot)

        # Create mesures
        created_mesures = []
        for item in payload.mesures:
            cap = by_code[item.code_capteur]
            mesure = Mesure(
                id_lot=lot.id_lot,
                id_capteur=cap.id_capteur,
                valeur=item.valeur,
                qualite=item.qualite,
            )
            mesure = await self.mesures.add(mesure)
            created_mesures.append(mesure)

        # Touch station activity
        station.derniere_activite = datetime.now(timezone.utc).replace(tzinfo=None)
        if station.statut not in (StatutStation.MAINTENANCE, StatutStation.DESACTIVEE):
            station.statut = StatutStation.EN_LIGNE

        # Decision engine
        id_bassin = station.id_bassin
        seuils = await self.seuils.list_by_bassin(id_bassin, actifs_only=True)
        engine_result = run_decision_engine(
            id_bassin=id_bassin,
            mesures=created_mesures,
            capteurs_by_id=by_id,
            seuils=seuils,
        )

        analyse = build_analyse(
            id_bassin=id_bassin,
            id_lot=lot.id_lot,
            result=engine_result,
        )
        analyse = await self.analyses.add(analyse)

        # Attach and persist recommandations
        for reco in engine_result.recommandations:
            reco.id_analyse = analyse.id_analyse
            await self.recommandations.add(reco)

        # Attach and persist alertes
        alertes_count = 0
        for alerte in engine_result.alertes:
            alerte.id_analyse = analyse.id_analyse
            await self.alertes.add(alerte)
            alertes_count += 1

        lot.statut = StatutLot.TRAITE
        await self.session.flush()

        # Timeline events (best-effort — table may be missing on old DBs)
        try:
            from app.models.enums import NiveauJournal
            from app.models.evenement import Evenement

            self.session.add(
                Evenement(
                    id_bassin=id_bassin,
                    id_station=station.id_station,
                    type_evenement="MESURE",
                    niveau=NiveauJournal.INFO,
                    titre=f"Lot {lot.identifiant_lot} traité",
                    message=(
                        f"IBT={float(analyse.score_ibt):.1f} — {analyse.etat.value} — "
                        f"{len(created_mesures)} mesure(s), {alertes_count} alerte(s)"
                    ),
                )
            )
            for alerte in engine_result.alertes[:5]:
                self.session.add(
                    Evenement(
                        id_bassin=id_bassin,
                        id_station=station.id_station,
                        id_capteur=alerte.id_capteur,
                        type_evenement="ALERTE",
                        niveau=NiveauJournal.CRITIQUE
                        if getattr(alerte.gravite, "value", "") == "CRITIQUE"
                        else NiveauJournal.AVERTISSEMENT,
                        titre=alerte.titre[:150],
                        message=alerte.message,
                    )
                )
            await self.session.flush()
        except Exception:
            pass

        return LotIngestResponse(
            id_lot=lot.id_lot,
            identifiant_lot=lot.identifiant_lot,
            statut=lot.statut.value,
            nb_mesures=len(created_mesures),
            id_analyse=analyse.id_analyse,
            score_ibt=float(analyse.score_ibt),
            etat=analyse.etat.value,
            alertes_creees=alertes_count,
            message="Lot reçu, analysé et alertes générées"
            if alertes_count
            else "Lot reçu et analysé",
        )

    async def get_lot(self, id_lot: int) -> LotAcquisition | None:
        return await self.lots.get(id_lot)
