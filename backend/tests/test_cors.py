"""Testes do middleware CORS."""

from fastapi.testclient import TestClient
from httpx import Response

from backend.app.main import app

client = TestClient(app)


def test_cors_preflight_de_origem_permitida() -> None:
    """OPTIONS de origem permitida recebe headers CORS corretos."""
    response: Response = client.options(
        "/api/bookmarks/import",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_cors_origem_nao_listada_nao_recebe_header() -> None:
    """Origem fora da lista não recebe `Access-Control-Allow-Origin`."""
    response: Response = client.options(
        "/api/bookmarks/import",
        headers={
            "Origin": "http://evil.example.com",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert "access-control-allow-origin" not in response.headers


def test_cors_get_simples_de_origem_permitida() -> None:
    """GET de origem permitida também recebe o header."""
    response: Response = client.get("/health", headers={"Origin": "http://localhost:5173"})
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
