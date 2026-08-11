"""Pydantic schema validation tests."""

import pytest
from pydantic import ValidationError

from app.models.enums import TypeCapteur
from app.schemas.iot import LotIngestRequest, MesureIngestItem
from app.schemas.seuil import SeuilCreate
from app.utils.pagination import PageResult


def test_lot_rejects_duplicate_codes():
    with pytest.raises(ValidationError):
        LotIngestRequest(
            identifiant_lot="LOT-1",
            date_mesure="2026-01-01T12:00:00",
            mesures=[
                MesureIngestItem(code_capteur="T1", valeur=25.0),
                MesureIngestItem(code_capteur="T1", valeur=26.0),
            ],
        )


def test_seuil_range_validation():
    with pytest.raises(ValidationError):
        SeuilCreate(
            id_bassin=1,
            type_parametre=TypeCapteur.TEMPERATURE,
            avertissement_min=30,
            avertissement_max=20,
            unite="°C",
        )

    ok = SeuilCreate(
        id_bassin=1,
        type_parametre=TypeCapteur.TEMPERATURE,
        avertissement_min=24,
        avertissement_max=30,
        critique_min=20,
        critique_max=34,
        unite="°C",
    )
    assert ok.avertissement_min == 24


def test_page_result_pages():
    page = PageResult.of(["a", "b"], total=25, page=1, page_size=10)
    assert page.pages == 3
    assert page.total == 25
