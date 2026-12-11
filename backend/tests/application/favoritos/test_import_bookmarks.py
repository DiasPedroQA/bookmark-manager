"""Testes puros da importação de favoritos."""

import pytest

from src.application.favoritos.dtos.import_result_dto import ImportResultDTO
from src.application.favoritos.use_cases.import_bookmarks import (
    BookmarkFileTooLarge,
    ImportBookmarksUseCase,
    InvalidBookmarkFile,
)


def test_import_nested_bookmarks() -> None:
    """Pastas aninhadas são preservadas no DTO."""
    html = b"""
    <DL><p>
      <DT><H3>Tech</H3>
      <DL><p>
        <DT><H3>Python</H3>
        <DL><p>
          <DT><A HREF="https://x.example" ADD_DATE="1">X</A>
        </DL><p>
      </DL><p>
    </DL><p>
    """

    result: ImportResultDTO = ImportBookmarksUseCase().execute(
        filename="favoritos.html",
        content=html,
        max_upload_bytes=1024,
    )

    assert result.bookmarks[0].folder_path == ("Tech", "Python")
    assert result.bookmarks[0].title == "X"


@pytest.mark.parametrize(
    argnames=("filename", "content", "limit", "expected"),
    argvalues=[
        ("favoritos.txt", b"x", 100, InvalidBookmarkFile),
        ("favoritos.html", b"", 100, InvalidBookmarkFile),
        ("favoritos.html", b"\xff\xfe", 100, InvalidBookmarkFile),
        ("favoritos.html", b"123", 2, BookmarkFileTooLarge),
    ],
)
def test_reject_invalid_files(
    filename: str,
    content: bytes,
    limit: int,
    expected: type[Exception],
) -> None:
    """Regras de validação do arquivo são preservadas."""
    with pytest.raises(expected_exception=expected):
        ImportBookmarksUseCase().execute(
            filename=filename,
            content=content,
            max_upload_bytes=limit,
        )
