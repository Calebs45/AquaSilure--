"""
API Technique IoT — stations ESP32 uniquement.

Auth: X-Station-Id + X-Station-Api-Key
(sauf POST /iot/register qui utilise un code d'activation).
"""

from fastapi import APIRouter, status

from app.dependencies.deps import CurrentStation, DbSession
from app.schemas.iot import LotIngestResponse
from app.schemas.iot_device import (
    CapteurDiscoveryRequest,
    CapteurDiscoveryResponse,
    ConfigurationAckRequest,
    EventIoTRequest,
    HeartbeatIoTRequest,
    MesuresIoTRequest,
    StationConfigIoTResponse,
    StationRegisterRequest,
    StationRegisterResponse,
)
from app.schemas.station import StationResponse
from app.schemas.iot import JournalStationResponse
from app.services.iot_device_service import IoTDeviceService
from app.services.pairing_service import PairingService

router = APIRouter()


@router.post(
    "/register",
    response_model=StationRegisterResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Enregistrement ESP32 via code d'activation",
    tags=["IoT — Station"],
)
async def iot_register(
    payload: StationRegisterRequest, db: DbSession
) -> StationRegisterResponse:
    return await PairingService(db).register_station(payload)


@router.post(
    "/measurements",
    response_model=LotIngestResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Envoi d'un lot de mesures + analyse IBT",
    tags=["IoT — Station"],
)
async def iot_measurements(
    payload: MesuresIoTRequest,
    station: CurrentStation,
    db: DbSession,
) -> LotIngestResponse:
    return await IoTDeviceService(db).post_mesures(station, payload)


# Alias français demandé dans le brief
@router.post(
    "/mesures",
    response_model=LotIngestResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Alias /iot/measurements",
    tags=["IoT — Station"],
    include_in_schema=False,
)
async def iot_mesures_alias(
    payload: MesuresIoTRequest,
    station: CurrentStation,
    db: DbSession,
) -> LotIngestResponse:
    return await IoTDeviceService(db).post_mesures(station, payload)


@router.post(
    "/heartbeat",
    response_model=StationResponse,
    summary="Keep-alive / RSSI / firmware",
    tags=["IoT — Station"],
)
async def iot_heartbeat(
    payload: HeartbeatIoTRequest,
    station: CurrentStation,
    db: DbSession,
) -> StationResponse:
    return await IoTDeviceService(db).heartbeat(station, payload)


@router.post(
    "/discovery",
    response_model=CapteurDiscoveryResponse,
    summary="Découverte / sync des capteurs matériels",
    tags=["IoT — Station"],
)
async def iot_discovery(
    payload: CapteurDiscoveryRequest,
    station: CurrentStation,
    db: DbSession,
) -> CapteurDiscoveryResponse:
    return await IoTDeviceService(db).discovery(station, payload)


@router.post(
    "/events",
    response_model=JournalStationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Événement technique station",
    tags=["IoT — Station"],
)
async def iot_events(
    payload: EventIoTRequest,
    station: CurrentStation,
    db: DbSession,
) -> JournalStationResponse:
    journal = await IoTDeviceService(db).event(station, payload)
    return JournalStationResponse.model_validate(journal)


@router.get(
    "/config",
    response_model=StationConfigIoTResponse,
    summary="Configuration poussée (capteurs, seuils, intervalles)",
    tags=["IoT — Station"],
)
async def iot_config(
    station: CurrentStation, db: DbSession
) -> StationConfigIoTResponse:
    return await IoTDeviceService(db).config(station)


@router.post(
    "/config/ack",
    summary="Accusé de réception / application d'une configuration station",
    tags=["IoT — Station"],
)
async def iot_config_ack(
    payload: ConfigurationAckRequest,
    station: CurrentStation,
    db: DbSession,
) -> dict:
    return await IoTDeviceService(db).configuration_ack(
        station,
        version=payload.version_configuration_bassin,
        statut=payload.statut,
        erreur=payload.erreur,
    )
