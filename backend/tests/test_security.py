"""Security helpers unit tests."""

from app.security.security import (
    create_access_token,
    create_refresh_token,
    generate_api_key,
    hash_api_key,
    hash_password,
    safe_decode_token,
    verify_api_key,
    verify_password,
)


def test_password_hash_roundtrip():
    h = hash_password("Secret123!")
    assert h != "Secret123!"
    assert verify_password("Secret123!", h)
    assert not verify_password("wrong", h)


def test_jwt_access_and_refresh():
    access = create_access_token(42, extra_claims={"email": "a@b.c"})
    payload = safe_decode_token(access)
    assert payload is not None
    assert payload["sub"] == "42"
    assert payload["type"] == "access"
    assert payload["email"] == "a@b.c"
    assert payload.get("jti")

    refresh = create_refresh_token(42)
    rp = safe_decode_token(refresh)
    assert rp is not None
    assert rp["type"] == "refresh"
    assert rp.get("jti")


def test_api_key_hash():
    key = generate_api_key()
    digest = hash_api_key(key)
    assert verify_api_key(key, digest)
    assert not verify_api_key("not-the-key", digest)


def test_invalid_token():
    assert safe_decode_token("not.a.jwt") is None
