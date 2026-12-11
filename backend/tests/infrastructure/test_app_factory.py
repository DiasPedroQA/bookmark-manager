"""Testes de composição dos modos API-only e UI + API."""

from fastapi import FastAPI
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient
from httpx import Response

from src.infrastructure.config.settings import Settings
from src.infrastructure.web.app_factory import create_app


def test_create_app_api_only() -> None:
    """O modo API-only cria uma aplicação funcional sem páginas."""
    app: FastAPI = create_app(settings=Settings(ui_enabled=False))

    response: Response = TestClient(app).get("/healthz")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert not any(
        isinstance(route, APIRoute) and route.path.startswith("/_nicegui") for route in app.routes
    )


def test_create_app_ui_enabled() -> None:
    """O modo UI + API também cria uma aplicação funcional."""
    app: FastAPI = create_app(settings=Settings(ui_enabled=True))

    client = TestClient(app)
    response: Response = client.get("/healthz")
    explorer: Response = client.get("/explorer")
    import_page: Response = client.get("/favoritos/import")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert explorer.status_code == 200
    assert import_page.status_code == 200
