"""Testes dos endpoints de exploração do sistema de arquivos."""

from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.main import app

client = TestClient(app)


def test_folders_retorna_400_para_caminho_inexistente(tmp_path: Path) -> None:
    """Caminho inválido vira 400, não 500."""
    inexistente = tmp_path / "nao_existe"
    response = client.get("/api/filesystem/folders", params={"path": str(inexistente)})
    assert response.status_code == 400


def test_folders_retorna_lista_de_strings(tmp_path: Path) -> None:
    """Subdiretórios são serializados como strings."""
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    response = client.get("/api/filesystem/folders", params={"path": str(tmp_path)})
    assert response.status_code == 200
    assert set(response.json()) == {str(tmp_path / "a"), str(tmp_path / "b")}


def test_files_retorna_400_para_caminho_inexistente(tmp_path: Path) -> None:
    """Caminho inválido vira 400, não 500."""
    inexistente = tmp_path / "nao_existe"
    response = client.get("/api/filesystem/files", params={"path": str(inexistente)})
    assert response.status_code == 400


def test_files_lista_htmls_no_diretorio(tmp_path: Path) -> None:
    """`.html` do diretório aparece; `.txt` não."""
    (tmp_path / "a.html").write_text("<html></html>")
    (tmp_path / "b.txt").write_text("x")
    response = client.get("/api/filesystem/files", params={"path": str(tmp_path)})
    assert response.status_code == 200
    nomes = [item["name"] for item in response.json()]
    assert nomes == ["a.html"]
