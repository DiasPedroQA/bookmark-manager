"""Testes de integração: API e tela servidas pela mesma aplicação."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.infraestrutura.aplicacao_web import criar_aplicacao


@pytest.fixture
def cliente(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """Aplicação apontando para uma pasta temporária com dados inventados."""
    (tmp_path / "favoritos.html").touch()
    (tmp_path / "contos.html").touch()
    monkeypatch.setenv("PASTA_RAIZ", str(tmp_path))
    return TestClient(criar_aplicacao())


def test_raiz_deve_entregar_a_tela(cliente: TestClient) -> None:
    """A tela é servida pelo mesmo processo da API."""
    resposta = cliente.get("/")

    assert resposta.status_code == 200
    assert "Gerenciador de Favoritos" in resposta.text


@pytest.mark.parametrize("consulta", ["", "?termo=", "?termo=%20%20"])
def test_busca_sem_termo_deve_trazer_so_os_favoritos(cliente: TestClient, consulta: str) -> None:
    """Sem termo, ou com termo em branco, vale o filtro de favoritos."""
    resposta = cliente.get(f"/api/busca{consulta}")

    assert resposta.status_code == 200
    assert [Path(caminho).name for caminho in resposta.json()] == ["favoritos.html"]


def test_aplicacao_com_raiz_inexistente_deve_falhar(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Uma pasta raiz errada é avisada na partida."""
    monkeypatch.setenv("PASTA_RAIZ", str(tmp_path / "nao-existe"))

    with pytest.raises(NotADirectoryError):
        criar_aplicacao()
