"""Arquivo de teste para a rota de saúde da aplicação."""

import sys
from pathlib import Path

from fastapi.testclient import TestClient

from backend.main import app

ROOT: Path = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(ROOT))

client = TestClient(app)


def test_health() -> None:
    """Testa a rota de saúde da aplicação."""
    response = client.get("/health")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "UP"
