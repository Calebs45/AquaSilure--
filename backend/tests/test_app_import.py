"""Ensure the FastAPI app imports and exposes expected routes."""

from fastapi.testclient import TestClient

from app.main import app


def test_openapi_loads():
    client = TestClient(app)
    r = client.get("/openapi.json")
    assert r.status_code == 200
    data = r.json()
    paths = data["paths"]

    # Métier
    assert "/api/v1/health" in paths
    assert "/api/v1/auth/login" in paths
    assert "/api/v1/users/me" in paths
    assert "/api/v1/exploitations" in paths
    assert "/api/v1/invitations-station" in paths
    assert "/api/v1/bassins/{id_bassin}/parametres" in paths
    assert "/api/v1/stations" in paths
    assert "/api/v1/dashboard/overview" in paths

    # IoT
    assert "/api/v1/iot/register" in paths
    assert "/api/v1/iot/measurements" in paths
    assert "/api/v1/iot/heartbeat" in paths
    assert "/api/v1/iot/discovery" in paths
    assert "/api/v1/iot/config" in paths

    # Technicien
    assert "/api/v1/tech/fleet" in paths
    assert "/api/v1/tech/stations" in paths
    assert "/api/v1/tech/stations/{id_station}/rotate-key" in paths
    assert "/api/v1/tech/capteurs/{id_capteur}/calibrate" in paths

    # Supervision F7-F9
    assert "/api/v1/supervision/bassins/{id_bassin}" in paths
    assert "/api/v1/supervision/stations/{id_station}" in paths
    assert "/api/v1/supervision/capteurs/{id_capteur}" in paths
    assert "/api/v1/sites" in paths
    assert "/api/v1/maintenance/interventions" in paths

    # Plus de CRUD technique client
    assert "/api/v1/users/{id_utilisateur}/activate" not in paths
    # POST capteurs ne doit plus être documenté comme création libre
    cap_post = paths.get("/api/v1/capteurs", {})
    assert "post" not in cap_post or cap_post.get("post", {}).get("deprecated")


def test_root():
    client = TestClient(app)
    r = client.get("/")
    assert r.status_code == 200
    assert r.json()["api"] == "/api/v1"


def test_health_no_db():
    client = TestClient(app)
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_auth_me_requires_token():
    client = TestClient(app)
    r = client.get("/api/v1/auth/me")
    assert r.status_code == 401


def test_members_requires_auth():
    client = TestClient(app)
    r = client.get("/api/v1/exploitations/1/members")
    assert r.status_code == 401


def test_tech_requires_auth():
    client = TestClient(app)
    r = client.get("/api/v1/tech/fleet")
    assert r.status_code == 401


def test_iot_register_validation():
    client = TestClient(app)
    r = client.post("/api/v1/iot/register", json={})
    assert r.status_code == 422
