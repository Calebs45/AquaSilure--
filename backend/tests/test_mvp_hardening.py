"""MVP hardening: denylist, IoT validation, rate limit, security headers."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.core.exceptions import BadRequestError
from app.main import app
from app.security.security import (
    create_access_token,
    create_refresh_token,
    safe_decode_token,
    token_expiry_unix,
)
from app.security.token_store import token_denylist
from app.utils.iot_validation import (
    validate_lot_timestamp,
    validate_mesures_count,
    validate_numeric_values,
)


class _M:
    def __init__(self, valeur):
        self.valeur = valeur


def test_token_denylist_revoke_and_check():
    token_denylist.clear()
    token = create_access_token(1)
    payload = safe_decode_token(token)
    assert payload is not None
    jti = payload["jti"]
    assert not token_denylist.is_revoked(jti)
    token_denylist.revoke(jti, token_expiry_unix(payload))
    assert token_denylist.is_revoked(jti)
    token_denylist.clear()


def test_refresh_and_access_have_jti():
    access = safe_decode_token(create_access_token(42))
    refresh = safe_decode_token(create_refresh_token(42))
    assert access and access.get("jti")
    assert refresh and refresh.get("jti")
    assert access["type"] == "access"
    assert refresh["type"] == "refresh"


def test_iot_timestamp_rejects_future():
    future = datetime.now(timezone.utc) + timedelta(hours=5)
    with pytest.raises(BadRequestError):
        validate_lot_timestamp(future)


def test_iot_timestamp_rejects_too_old():
    old = datetime.now(timezone.utc) - timedelta(days=10)
    with pytest.raises(BadRequestError):
        validate_lot_timestamp(old)


def test_iot_timestamp_accepts_now():
    now = datetime.now(timezone.utc)
    ts = validate_lot_timestamp(now)
    assert ts.tzinfo is None


def test_iot_mesures_count_limits():
    with pytest.raises(BadRequestError):
        validate_mesures_count([])
    validate_mesures_count([_M(1.0)])
    with pytest.raises(BadRequestError):
        validate_mesures_count([_M(1.0)] * 500)


def test_iot_numeric_values():
    validate_numeric_values([_M(1.5), _M(0)])
    with pytest.raises(BadRequestError):
        validate_numeric_values([_M(float("nan"))])
    with pytest.raises(BadRequestError):
        validate_numeric_values([_M(1e12)])


def test_security_headers_present():
    client = TestClient(app)
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    assert r.headers.get("X-Content-Type-Options") == "nosniff"
    assert r.headers.get("X-Frame-Options") == "DENY"
    csp = r.headers.get("Content-Security-Policy", "")
    assert "default-src 'none'" in csp


def test_docs_csp_allows_swagger_assets():
    """Regression: strict CSP blanked Swagger UI despite HTTP 200."""
    client = TestClient(app)
    r = client.get("/docs")
    assert r.status_code == 200
    csp = r.headers.get("Content-Security-Policy", "")
    assert "cdn.jsdelivr.net" in csp or "unsafe-inline" in csp
    assert "default-src 'none'" not in csp
    assert len(r.text) > 100
    assert "swagger" in r.text.lower() or "openapi" in r.text.lower()


def test_rate_limit_headers_on_health_skipped_but_root_ok():
    client = TestClient(app)
    r = client.get("/")
    assert r.status_code == 200
    # rate limit may or may not apply to root; headers from security always
    assert "X-Content-Type-Options" in r.headers


def test_openapi_has_rapports_and_logout():
    client = TestClient(app)
    paths = client.get("/openapi.json").json()["paths"]
    assert "/api/v1/rapports/bassin/{id_bassin}/synthese" in paths
    assert "/api/v1/auth/logout" in paths
