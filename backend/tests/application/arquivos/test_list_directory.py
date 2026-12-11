"""backend/tests/application/arquivos/test_list_directory.py.

Testes puros do caso de uso de listagem de diretórios.
"""

import pytest

from src.application.arquivos.dtos.directory_listing_dto import DirectoryListingDTO
from src.application.arquivos.use_cases.list_directory import ListDirectoryUseCase
from src.domain.arquivos.exceptions.file_errors import (
    FileNotFound,
    NotADirectory,
    PathTraversal,
)

from .fakes.in_memory_file_system import InMemoryFileSystem


def test_lists_dirs_first_and_case_insensitive() -> None:
    """Pastas aparecem primeiro e nomes usam ordenação case-insensitive."""
    fs = InMemoryFileSystem()
    fs.add_dir("Zebra")
    fs.add_dir("abelha")
    fs.add_file("b.txt", 3)
    fs.add_file("A.txt", 2)

    dto = ListDirectoryUseCase(fs).execute(".")

    assert [entry.name for entry in dto.entries] == ["abelha", "Zebra", "A.txt", "b.txt"]
    assert dto.total == 4


def test_empty_directory() -> None:
    """Diretório vazio produz uma tupla vazia."""
    fs = InMemoryFileSystem()
    fs.add_dir("empty")

    dto: DirectoryListingDTO = ListDirectoryUseCase(fs).execute("empty")

    assert not dto.entries
    assert dto.total == 0


def test_missing_directory() -> None:
    """Diretório inexistente levanta FileNotFound."""
    with pytest.raises(expected_exception=FileNotFound):
        ListDirectoryUseCase(InMemoryFileSystem()).execute("missing")


def test_file_is_not_directory() -> None:
    """Arquivo passado para listagem levanta NotADirectory."""
    fs = InMemoryFileSystem()
    fs.add_file("arquivo.txt")

    with pytest.raises(expected_exception=NotADirectory):
        ListDirectoryUseCase(fs).execute("arquivo.txt")


def test_traversal_is_rejected_before_port() -> None:
    """Traversal é rejeitado antes do acesso ao filesystem."""
    with pytest.raises(expected_exception=PathTraversal):
        ListDirectoryUseCase(InMemoryFileSystem()).execute("../etc")
