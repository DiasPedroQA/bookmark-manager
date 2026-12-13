"""Backend/tests/test_api.py.

Testes HTTP consolidados da aplicação.
"""

from pathlib import Path

from fastapi.testclient import TestClient
from httpx import Response

from src.infrastructure.config import Settings
from src.infrastructure.web import create_app


def test_health_ready_and_openapi() -> None:
    """Endpoints base e contrato OpenAPI estão disponíveis."""
    app = create_app(Settings(filesystem_root=Path("./test-data"), ui_enabled=False))
    client = TestClient(app)
    assert client.get("/healthz").json() == {"status": "ok"}
    assert client.get("/readyz").json()["ui_enabled"] is False
    paths = app.openapi()["paths"]
    assert "/api/v1/arquivos" in paths
    assert "/api/bookmarks/import" in paths
    assert "/api/bookmarks/export" in paths


def test_import_and_export_contracts() -> None:
    """Importação e exportação preservam o contrato público."""
    app = create_app(Settings(filesystem_root=Path("./test-data"), ui_enabled=False))
    client = TestClient(app)
    html = b"<DL><H3>Tech</H3><DL><A HREF='https://x.example'>X</A></DL></DL>"
    imported: Response = client.post(
        "/api/bookmarks/import",
        files={"file": ("favoritos.html", html, "text/html")},
    )
    assert imported.status_code == 200
    assert imported.json()["bookmarks"][0]["caminho_da_pasta"] == ["Tech"]

    exported: Response = client.post(
        "/api/bookmarks/export",
        json={
            "format": "json",
            "bookmarks": [
                {
                    "titulo": "X",
                    "url": "https://x.example",
                    "caminho_da_pasta": ["Tech"],
                }
            ],
        },
    )
    assert exported.status_code == 200
    assert '"url": "https://x.example"' in exported.text


def test_invalid_export_and_missing_file() -> None:
    """Erros de validação mantêm status HTTP claros."""
    app = create_app(Settings(filesystem_root=Path("./test-data"), ui_enabled=False))
    client = TestClient(app)
    invalid_export: Response = client.post(
        "/api/bookmarks/export",
        json={"format": "xml", "bookmarks": []},
    )
    missing: Response = client.get("/api/v1/arquivos", params={"path": "missing"})
    assert invalid_export.status_code == 400
    assert missing.status_code == 404


def test_ui_modes() -> None:
    """UI é montada somente quando habilitada."""
    api_only = create_app(Settings(filesystem_root=Path("./test-data"), ui_enabled=False))
    with_ui = create_app(Settings(filesystem_root=Path("./test-data"), ui_enabled=True))
    assert TestClient(api_only).get("/healthz").status_code == 200
    client = TestClient(with_ui)
    assert client.get("/explorer").status_code == 200
    assert client.get("/favoritos/import").status_code == 200
