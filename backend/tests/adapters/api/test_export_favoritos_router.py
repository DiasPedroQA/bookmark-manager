"""Testes HTTP da exportação de favoritos."""

from fastapi.testclient import TestClient

from src.infrastructure.config.settings import Settings
from src.infrastructure.web.app_factory import create_app


def test_export_json_endpoint() -> None:
    """Endpoint exporta JSON com status 200."""
    app = create_app(Settings(filesystem_root="./test-data", ui_enabled=False))

    response = TestClient(app).post(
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
    app = create_app(Settings(filesystem_root="./test-data", ui_enabled=False))

    response = TestClient(app).post(
        "/api/bookmarks/export",
        json={"format": "xml", "bookmarks": []},
    )

    assert response.status_code == 400
