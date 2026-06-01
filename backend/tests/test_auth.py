from backend.app.core.auth import is_operator_api_key_valid
from backend.app.core.config import Settings


def build_settings(operator_api_key: str | None = None) -> Settings:
    return Settings(
        SECRET_KEY="secret",
        ENCRYPTION_KEY="MDEyMzQ1Njc4OUFCQ0RFRjAxMjM0NTY3ODlBQkNERUY=",
        OPERATOR_API_KEY=operator_api_key,
    )


def test_operator_api_key_is_optional_for_local_development():
    assert is_operator_api_key_valid(build_settings(), None) is True


def test_operator_api_key_rejects_missing_or_wrong_key_when_configured():
    settings = build_settings("expected")
    assert is_operator_api_key_valid(settings, None) is False
    assert is_operator_api_key_valid(settings, "wrong") is False
    assert is_operator_api_key_valid(settings, "expected") is True
