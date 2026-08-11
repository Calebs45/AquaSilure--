import pytest
from pydantic import ValidationError

from app.schemas.referentiel import ParametreReferenceCreate


def test_reference_rejects_inverted_range() -> None:
    with pytest.raises(ValidationError):
        ParametreReferenceCreate(
            id_espece=1,
            id_type_parametre=1,
            unite="°C",
            minimum=30,
            maximum=20,
        )


def test_reference_accepts_provisional_range() -> None:
    reference = ParametreReferenceCreate(
        id_espece=1,
        id_type_parametre=1,
        unite="mg/L",
        minimum=2.0,
        maximum=12.0,
        optimum_min=5.0,
        optimum_max=8.0,
        statut_validation="PROVISOIRE",
    )
    assert reference.statut_validation == "PROVISOIRE"
