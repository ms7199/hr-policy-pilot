"""Settings parsing and production safety checks."""

from typing import Any

import pytest
from pydantic import ValidationError

from app.core.config import Settings


def _settings(**overrides: Any) -> Settings:
    values: dict[str, Any] = {
        "database_url": "postgresql+asyncpg://u:p@localhost:5432/db",
        "jwt_secret": "x" * 64,
        "groq_api_key": "gsk_test",
        # The dev .env turns this on and reaches the process environment; pin it here.
        "demo_login_enabled": False,
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)


def test_comma_separated_lists_are_parsed() -> None:
    settings = _settings(
        cors_origins="http://a.test, http://b.test", allowed_extensions=".PDF,docx"
    )
    assert settings.cors_origins == ["http://a.test", "http://b.test"]
    assert settings.allowed_extensions == ["pdf", "docx"]


def test_empty_optional_secret_becomes_none() -> None:
    assert _settings(sentry_dsn="").sentry_dsn is None


def test_secrets_are_hidden_in_repr() -> None:
    assert "x" * 64 not in repr(_settings())


def test_prod_rejects_placeholder_jwt_secret() -> None:
    with pytest.raises(ValidationError, match="JWT_SECRET"):
        _settings(app_env="prod", jwt_secret="generate-with-openssl-rand-hex-32")


def test_prod_requires_groq_key() -> None:
    with pytest.raises(ValidationError, match="GROQ_API_KEY"):
        _settings(app_env="prod", groq_api_key="")


def test_prod_accepts_valid_settings() -> None:
    settings = _settings(app_env="prod")
    assert settings.is_prod
    assert settings.json_logs


def test_demo_login_is_off_by_default() -> None:
    assert Settings.model_fields["demo_login_enabled"].default is False


def test_prod_refuses_demo_login() -> None:
    with pytest.raises(ValidationError, match="DEMO_LOGIN_ENABLED"):
        _settings(app_env="prod", demo_login_enabled=True)
