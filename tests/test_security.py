from app.core.security import create_access_token, decode_token


def test_token_roundtrip() -> None:
    token = create_access_token("admin@erp.com")

    assert decode_token(token) == "admin@erp.com"


def test_invalid_token() -> None:
    assert decode_token("token-invalido") is None
