"""Teste da rota de saúde da aplicação."""

from fastapi.testclient import TestClient

from backend.app.main import app

client = TestClient(app)


def test_health() -> None:
    """Verifica que /health responde UP e identifica o backend."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "UP"
    assert data["backend"] == "python-fastapi"
