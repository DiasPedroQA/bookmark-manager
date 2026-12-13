"""Backend/tests/test_application.py.

Testes consolidados dos casos de uso.
"""

import pytest

from src.application.bookmarks import (
    BookmarkExportItem,
    BookmarkFileTooLarge,
    ExportBookmarks,
    ImportBookmarks,
    InvalidBookmarkFile,
    UnsupportedExportFormat,
)
from src.application.filesystem import ListDirectory
from src.domain.filesystem import FileNotFound, NotADirectory, PathTraversal
from tests.fakes import InMemoryFileSystem


def test_list_directory_order() -> None:
    """Pastas aparecem primeiro e nomes são case-insensitive."""
    fs = InMemoryFileSystem()
    fs.add_dir("Zebra")
    fs.add_dir("abelha")
    fs.add_file("A.txt")
    fs.add_file("b.txt")
    listing = ListDirectory(fs).execute(".")
    assert [entry.name for entry in listing.entries] == ["abelha", "Zebra", "A.txt", "b.txt"]


def test_list_directory_errors() -> None:
    """Caminhos inválidos e inexistentes são rejeitados."""
    fs = InMemoryFileSystem()
    fs.add_file("arquivo.txt")
    with pytest.raises(FileNotFound):
        ListDirectory(fs).execute("missing")
    with pytest.raises(NotADirectory):
        ListDirectory(fs).execute("arquivo.txt")
    with pytest.raises(PathTraversal):
        ListDirectory(fs).execute("../etc")


def test_import_nested_bookmarks() -> None:
    """Importação preserva pastas aninhadas."""
    html = b"<DL><H3>Tech</H3><DL><H3>Python</H3><DL><A HREF='https://x'>X</A></DL></DL></DL>"
    result = ImportBookmarks().execute(
        filename="favoritos.html",
        content=html,
        max_upload_bytes=1024,
    )
    assert result.bookmarks[0].folder_path == ("Tech", "Python")


@pytest.mark.parametrize(
    ("filename", "content", "limit", "error"),
    [
        ("x.txt", b"x", 100, InvalidBookmarkFile),
        ("x.html", b"", 100, InvalidBookmarkFile),
        ("x.html", b"\xff", 100, InvalidBookmarkFile),
        ("x.html", b"123", 2, BookmarkFileTooLarge),
    ],
)
def test_import_rejects_invalid_files(
    filename: str,
    content: bytes,
    limit: int,
    error: type[Exception],
) -> None:
    """Validações de arquivo são aplicadas."""
    with pytest.raises(error):
        ImportBookmarks().execute(
            filename=filename,
            content=content,
            max_upload_bytes=limit,
        )


def test_export_formats_and_formula_guard() -> None:
    """JSON, CSV e Markdown são exportados; CSV neutraliza fórmulas."""
    bookmarks = (BookmarkExportItem(title="=SUM(A1)", url="https://example.com"),)
    assert "https://example.com" in ExportBookmarks().execute(
        bookmarks=bookmarks,
        export_format="json",
    )
    csv_text = ExportBookmarks().execute(bookmarks=bookmarks, export_format="csv")
    assert "'=SUM(A1)" in csv_text
    markdown = ExportBookmarks().execute(bookmarks=bookmarks, export_format="markdown")
    assert markdown.startswith("# Favoritos Exportados")
    with pytest.raises(UnsupportedExportFormat):
        ExportBookmarks().execute(bookmarks=bookmarks, export_format="xml")
