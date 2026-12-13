"""Backend/src/application/bookmarks.py.

Casos de uso puros de importação e exportação de favoritos.
"""

import csv
import io
import json
from dataclasses import dataclass

from src.domain.bookmarks import Bookmark, parse_bookmarks


@dataclass(frozen=True)
class ImportedBookmark:
    """Favorito serializável produzido pela importação."""

    title: str
    url: str
    add_date: str | None
    folder_path: tuple[str, ...]


@dataclass(frozen=True)
class ImportResult:
    """Resultado puro da importação."""

    bookmarks: tuple[ImportedBookmark, ...]


@dataclass(frozen=True)
class BookmarkExportItem:
    """Dados necessários para exportar um favorito."""

    title: str
    url: str
    add_date: str | None = None
    folder_path: tuple[str, ...] = ()


class InvalidBookmarkFile(ValueError):  # noqa: N818
    """Arquivo não atende às regras de importação."""


class BookmarkFileTooLarge(ValueError):  # noqa: N818
    """Arquivo ultrapassa o limite configurado."""


class UnsupportedExportFormat(ValueError):  # noqa: N818
    """Formato de exportação não suportado."""


class ImportBookmarks:
    """Valida o arquivo bruto e transforma HTML em favoritos."""

    def execute(
        self,
        *,
        filename: str,
        content: bytes,
        max_upload_bytes: int,
    ) -> ImportResult:
        """Importa sem depender de HTTP ou Pydantic."""
        if filename.rsplit(".", maxsplit=1)[-1].lower() not in {"html", "htm"}:
            raise InvalidBookmarkFile("O arquivo precisa ter extensão HTML ou HTM")
        if not content:
            raise InvalidBookmarkFile("Arquivo vazio")
        if len(content) > max_upload_bytes:
            raise BookmarkFileTooLarge("Arquivo acima do limite permitido")
        try:
            html_content = content.decode("utf-8-sig")
        except UnicodeDecodeError as error:
            raise InvalidBookmarkFile("Arquivo não está em UTF-8") from error

        bookmarks: list[Bookmark] = parse_bookmarks(html_content)
        return ImportResult(
            bookmarks=tuple(
                ImportedBookmark(
                    title=bookmark.title,
                    url=bookmark.url,
                    add_date=bookmark.add_date,
                    folder_path=bookmark.folder_path,
                )
                for bookmark in bookmarks
            )
        )


class ExportBookmarks:
    """Converte favoritos em JSON, CSV ou Markdown."""

    SUPPORTED_FORMATS = frozenset({"json", "csv", "markdown", "md"})

    def execute(
        self,
        *,
        bookmarks: tuple[BookmarkExportItem, ...],
        export_format: str,
    ) -> str:
        """Exporta a coleção no formato solicitado."""
        normalized = export_format.lower().lstrip(".")
        if normalized not in self.SUPPORTED_FORMATS:
            raise UnsupportedExportFormat(f"Formato não suportado: {export_format}")
        if normalized == "json":
            return self._to_json(bookmarks)
        if normalized == "csv":
            return self._to_csv(bookmarks)
        return self._to_markdown(bookmarks)

    @staticmethod
    def _to_json(bookmarks: tuple[BookmarkExportItem, ...]) -> str:
        data = [
            {
                "title": item.title,
                "url": item.url,
                "add_date": item.add_date,
                "folder_path": list(item.folder_path),
            }
            for item in bookmarks
        ]
        return json.dumps(data, ensure_ascii=False, indent=2)

    @staticmethod
    def _to_csv(bookmarks: tuple[BookmarkExportItem, ...]) -> str:
        output = io.StringIO()
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(("title", "url", "add_date", "folder_path"))
        for item in bookmarks:
            writer.writerow(
                ExportBookmarks._neutralize_formula(value)
                for value in (
                    item.title,
                    item.url,
                    item.add_date or "",
                    "/".join(item.folder_path),
                )
            )
        return output.getvalue()

    @staticmethod
    def _to_markdown(bookmarks: tuple[BookmarkExportItem, ...]) -> str:
        lines = [
            "# Favoritos Exportados",
            "",
            f"Total de links: {len(bookmarks)}",
            "",
            "| Titulo | URL | Pasta | Data de adicao |",
            "| :--- | :--- | :--- | :--- |",
        ]
        for item in bookmarks:
            title = item.title.replace("|", "\\|")
            url = item.url.replace("\\", "\\\\").replace("|", "\\|")
            folder = "/".join(item.folder_path).replace("|", "\\|")
            lines.append(f"| {title} | `{url}` | {folder} | {item.add_date or ''} |")
        return "\n".join(lines) + "\n"

    @staticmethod
    def _neutralize_formula(value: str) -> str:
        return f"'{value}" if value.lstrip().startswith(("=", "+", "-", "@")) else value
