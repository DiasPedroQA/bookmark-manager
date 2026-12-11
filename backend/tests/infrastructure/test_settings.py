"""Testes de configuração da aplicação."""

from pathlib import Path

import pytest

from src.infrastructure.config.settings import Settings, get_settings


def test_settings_le_settings_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """As variáveis de ambiente atualizam os campos de settings."""
    monkeypatch.setenv("FILESYSTEM_ROOT", "./sandbox")
    monkeypatch.setenv("UI_ENABLED", "true")
    monkeypatch.setenv("API_PREFIX", "/api/v1")
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")
    monkeypatch.setenv("CORS_ORIGINS", "http://a.com,http://b.com")
    get_settings.cache_clear()

    settings = get_settings()

    assert settings.filesystem_root == Path("./sandbox")
    assert settings.ui_enabled is True
    assert settings.api_prefix == "/api/v1"
    assert settings.log_level == "DEBUG"
    assert settings.cors_origins == ["http://a.com", "http://b.com"]


def test_cors_origins_accepts_comma_separated_string() -> None:
    """Origens separadas por vírgulas são convertidas em lista."""
    settings = Settings.model_validate({"cors_origins": "http://a.com,http://b.com"})

    assert settings.cors_origins == ["http://a.com", "http://b.com"]


def test_get_settings_is_cached(monkeypatch: pytest.MonkeyPatch) -> None:
    """Chamadas subsequentes reutilizam a mesma instância."""
    monkeypatch.setenv("UI_ENABLED", "false")
    get_settings.cache_clear()

    first: Settings = get_settings()
    second: Settings = get_settings()

    assert first is second
