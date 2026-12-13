"""Backend/tests/test_domain.py.

Testes puros das entidades e value objects.
"""

from dataclasses import FrozenInstanceError
from datetime import UTC, datetime

import pytest

from src.domain.bookmarks import Bookmark, parse_bookmarks
from src.domain.filesystem import FileEntry, InvalidPath, Path, PathTraversal


@pytest.mark.parametrize(
    ("raw", "normalized"),
    [(".", "."), ("a", "a"), ("a/b", "a/b"), ("ação.txt", "ação.txt")],
)
def test_path_normalization(raw: str, normalized: str) -> None:
    """Caminhos válidos são normalizados."""
    assert Path(raw).raw == normalized


@pytest.mark.parametrize(
    "raw",
    ["", "/etc/passwd", "C:/x", "a\\b", "../x", "a/../b", "a\x00b"],
)
def test_path_rejects_invalid(raw: str) -> None:
    """Caminhos perigosos são rejeitados."""
    with pytest.raises((InvalidPath, PathTraversal)):
        Path(raw)


def test_path_is_immutable() -> None:
    """Path é congelado."""
    path = Path("a")
    with pytest.raises(FrozenInstanceError):
        path.raw = "b"  # type: ignore[misc]


def test_file_entry_validations() -> None:
    """Metadados inválidos são rejeitados."""
    with pytest.raises(InvalidPath):
        FileEntry("", Path("."), 0, False, datetime.now(UTC))
    with pytest.raises(InvalidPath):
        FileEntry("a", Path("a"), -1, False, datetime.now(UTC))


def test_bookmark_parser_preserves_folders() -> None:
    """Parser preserva hierarquia e links."""
    html = """
    <DL><DT><H3>Tech</H3><DL><DT><H3>Python</H3>
    <DL><DT><A HREF="https://example.com">Exemplo</A></DL>
    </DL></DL>
    """
    assert parse_bookmarks(html) == [
        Bookmark(
            title="Exemplo",
            url="https://example.com",
            folder_path=("Tech", "Python"),
        )
    ]
