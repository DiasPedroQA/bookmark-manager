"""Fixtures compartilhadas dos testes do backend."""

from pathlib import Path

import pytest
from fastapi import FastAPI

from src.infrastructure.config.settings import Settings
from src.infrastructure.web.app_factory import create_app


@pytest.fixture
def app_api_only() -> FastAPI:
    """Cria a aplicação no modo API-only."""
    return create_app(settings=Settings(filesystem_root=Path("./data"), ui_enabled=False))


@pytest.fixture
def app_with_ui(monkeypatch: pytest.MonkeyPatch) -> FastAPI:
    """Cria a aplicação com UI habilitada."""
    monkeypatch.setenv("UI_ENABLED", "true")
    return create_app(settings=Settings(filesystem_root=Path("./data"), ui_enabled=True))
