"""Testes HTTP da exportação de favoritos."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx import Response

from src.infrastructure.config.settings import Settings
from src.infrastructure.web.app_factory import create_app


def test_export_json_endpoint() -> None:
    """Endpoint exporta JSON com status 200."""
    app: FastAPI = create_app(Settings(filesystem_root=Path("./test-data"), ui_enabled=False))

    response: Response = TestClient(app).post(
        "/api/bookmarks/export",
        json={
            "format": "json",
            "bookmarks": [
                {
                    "titulo": "OpenAI",
                    "url": "https://openai.com",
                    "caminho_da_pasta": ["Tech"],
                }
            ],
        },
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/json")
    assert '"url": "https://openai.com"' in response.text


def test_export_unknown_format_returns_bad_request() -> None:
    """Formato inválido é convertido em 400."""
    app: FastAPI = create_app(
        settings=Settings(filesystem_root=Path("./test-data"), ui_enabled=False)
    )

    response: Response = TestClient(app).post(
        "/api/bookmarks/export",
        json={"format": "xml", "bookmarks": []},
    )

    assert response.status_code == 400
