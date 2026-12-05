# backend/tests/services/test_filesystem_service.py
# pylint: disable=C1803

"""Testes do serviço de exploração do sistema de arquivos."""

from pathlib import Path

from backend.app.services.filesystem_service import list_html_files


def test_empty_directory_returns_empty_list(
    tmp_path: Path,
) -> None:
    """Deve retornar lista vazia quando o diretório não possui arquivos HTML."""
    result: list[dict[str, str]] = list_html_files(
        path=str(tmp_path)
    )

    assert result == []
