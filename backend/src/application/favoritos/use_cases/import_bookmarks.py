"""Caso de uso de importação de favoritos."""

from src.application.favoritos.dtos.import_result_dto import (
    ImportedBookmarkDTO,
    ImportResultDTO,
)
from src.domain.favoritos.bookmark_parser import parse_bookmarks
from src.domain.favoritos.entities.bookmark import Bookmark


class InvalidBookmarkFile(ValueError):  # noqa: N818
    """Arquivo não atende às regras de importação."""


class BookmarkFileTooLarge(ValueError):  # noqa: N818
    """Arquivo ultrapassa o limite configurado."""


class ImportBookmarksUseCase:
    """Valida o conteúdo bruto e transforma HTML em favoritos."""

    def execute(
        self,
        *,
        filename: str,
        content: bytes,
        max_upload_bytes: int,
    ) -> ImportResultDTO:
        """Importa o conteúdo sem conhecer HTTP ou Pydantic."""
        if filename.rsplit(".", maxsplit=1)[-1].lower() not in {"html", "htm"}:
            raise InvalidBookmarkFile("O arquivo precisa ter extensão HTML ou HTM")
        if not content:
            raise InvalidBookmarkFile("Arquivo vazio")
        if len(content) > max_upload_bytes:
            raise BookmarkFileTooLarge("Arquivo acima do limite permitido")

        try:
            html_content: str = content.decode("utf-8-sig")
        except UnicodeDecodeError as error:
            raise InvalidBookmarkFile("Arquivo não está em UTF-8") from error

        bookmarks: list[Bookmark] = parse_bookmarks(html_content)
        return ImportResultDTO(
            bookmarks=tuple(
                ImportedBookmarkDTO(
                    title=bookmark.title,
                    url=bookmark.url,
                    add_date=bookmark.add_date,
                    folder_path=bookmark.folder_path,
                )
                for bookmark in bookmarks
            )
        )
