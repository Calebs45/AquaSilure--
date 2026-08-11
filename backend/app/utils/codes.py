"""Code generators (activation, capteur, station id)."""

from __future__ import annotations

import secrets
import string


def generate_activation_code() -> str:
    """Format AQS-XXXX-XXXX (hex-ish readable)."""
    alphabet = string.ascii_uppercase + string.digits
    # avoid ambiguous chars
    alphabet = alphabet.replace("O", "").replace("0", "").replace("I", "").replace("1", "")
    p1 = "".join(secrets.choice(alphabet) for _ in range(4))
    p2 = "".join(secrets.choice(alphabet) for _ in range(4))
    return f"AQS-{p1}-{p2}"


def generate_station_identifiant(numero_serie: str) -> str:
    clean = "".join(ch for ch in numero_serie.upper() if ch.isalnum())[:16]
    suffix = secrets.token_hex(3).upper()
    return f"ESP32-{clean or 'DEV'}-{suffix}"


def generate_capteur_code(type_capteur: str, index: int) -> str:
    prefix = {
        "TEMPERATURE": "TEMP",
        "PH": "PH",
        "TURBIDITE": "TURB",
        "OXYGENE_DISSOUS": "DO",
        "NIVEAU_EAU": "NIV",
        "NIVEAU_ALIMENT": "FEED",
    }.get(type_capteur, "CAP")
    return f"{prefix}-{index:03d}"


def libelle_capteur(type_capteur: str) -> str:
    return {
        "TEMPERATURE": "Température",
        "PH": "pH",
        "TURBIDITE": "Turbidité",
        "OXYGENE_DISSOUS": "Oxygène dissous",
        "NIVEAU_EAU": "Niveau d'eau",
        "NIVEAU_ALIMENT": "Niveau d'aliment",
    }.get(type_capteur, type_capteur)
