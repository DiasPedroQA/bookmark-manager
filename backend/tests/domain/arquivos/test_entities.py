"""Testes puros das entidades de arquivos."""

from datetime import UTC, datetime

import pytest

from src.domain.arquivos.entities.file import FileEntry
from src.domain.arquivos.exceptions.file_errors import InvalidPath
from src.domain.arquivos.value_objects.path import Path


def test_file_entry_validations() -> None:
    """Metadados inválidos são rejeitados."""
    with pytest.raises(expected_exception=InvalidPath):
        FileEntry(
            name="",
            path=Path(raw="."),
            size_bytes=0,
            is_symlink=False,
            modified_at=datetime.now(UTC),
        )
    with pytest.raises(expected_exception=InvalidPath):
        FileEntry(
            name="a",
            path=Path(raw="a"),
            size_bytes=-1,
            is_symlink=False,
            modified_at=datetime.now(UTC),
        )
    with pytest.raises(expected_exception=InvalidPath):
        FileEntry(
            name="a", path=Path(raw="a"), size_bytes=0, is_symlink=False, modified_at=datetime.now()
        )
