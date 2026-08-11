from app.schemas.auth import LoginRequest


def test_demo_login_email_is_valid_for_api_validation():
    payload = LoginRequest(
        email="admin@aquasilure.cm",
        mot_de_passe="Admin123!",
    )
    assert str(payload.email) == "admin@aquasilure.cm"
