"""Testes de contrato da aplicação consolidada."""

from pathlib import Path
from typing import Any

from fastapi import FastAPI, Response
from fastapi.testclient import TestClient

from src.infrastructure.config.settings import Settings
from src.infrastructure.web.app_factory import create_app


def test_openapi_lists_unified_routes() -> None:
    """A aplicação nova expõe saúde, arquivos e favoritos."""
    app: FastAPI = create_app(
        settings=Settings(filesystem_root=Path("./test-data"), ui_enabled=False)
    )
    paths: dict[str, Any] = app.openapi()["paths"]

    assert "/healthz" in paths
    assert "/readyz" in paths
    assert "/api/v1/arquivos" in paths
    assert "/api/bookmarks/import" in paths
    assert "/api/bookmarks/export" in paths


def test_cors_allowed_origin_is_returned() -> None:
    """CORS configurável continua ativo na aplicação consolidada."""
    app: FastAPI = create_app(
        settings=Settings(
            filesystem_root=Path("./test-data"),
            ui_enabled=False,
            cors_origins=["http://localhost:8080"],
        )
    )

    response: Response = TestClient(app).get(
        "/healthz",
        headers={"Origin": "http://localhost:8080"},
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:8080"
