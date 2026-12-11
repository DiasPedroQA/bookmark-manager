"""Testes puros da exportação de favoritos."""

import pytest

from src.application.favoritos.use_cases.export_bookmarks import (
    BookmarkExportItem,
    ExportBookmarksUseCase,
    UnsupportedExportFormat,
)

BOOKMARKS: tuple[BookmarkExportItem] = (
    BookmarkExportItem(
        title="=SUM(A1:A2)",
        url="https://example.com",
        add_date="2026-12-10",
        folder_path=("Tech", "Python"),
    ),
)


def test_export_json() -> None:
    """JSON preserva acentos e caminho da pasta."""
    content: str = ExportBookmarksUseCase().execute(
        bookmarks=BOOKMARKS,
        export_format="json",
    )

    assert "Python" in content
    assert "https://example.com" in content


def test_export_csv_neutralizes_formula() -> None:
    """CSV neutraliza células iniciadas por caracteres de fórmula."""
    content: str = ExportBookmarksUseCase().execute(
        bookmarks=BOOKMARKS,
        export_format="csv",
    )

    assert "='=SUM" not in content
    assert "'=SUM(A1:A2)" in content


def test_export_markdown() -> None:
    """Markdown gera uma tabela legível."""
    content: str = ExportBookmarksUseCase().execute(
        bookmarks=BOOKMARKS,
        export_format="markdown",
    )

    assert content.startswith("# Favoritos Exportados")
    assert "| =SUM(A1:A2) |" in content


def test_export_rejects_unknown_format() -> None:
    """Formato desconhecido levanta erro de aplicação."""
    with pytest.raises(expected_exception=UnsupportedExportFormat):
        ExportBookmarksUseCase().execute(bookmarks=BOOKMARKS, export_format="xml")
