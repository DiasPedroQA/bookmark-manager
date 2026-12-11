"""Caso de uso puro para exportar favoritos em formatos textuais."""

from __future__ import annotations

import csv
import io
import json
from dataclasses import dataclass


@dataclass(frozen=True)
class BookmarkExportItem:
    """Dados necessários para exportar um favorito."""

    title: str
    url: str
    add_date: str | None = None
    folder_path: tuple[str, ...] = ()


class UnsupportedExportFormat(ValueError):  # noqa: N818
    """Formato de exportação não suportado."""


class ExportBookmarksUseCase:
    """Converte favoritos em JSON, CSV ou Markdown."""

    SUPPORTED_FORMATS = frozenset({"json", "csv", "markdown", "md"})

    def execute(
        self,
        *,
        bookmarks: tuple[BookmarkExportItem, ...],
        format: str,
    ) -> str:
        """Exporta a coleção no formato solicitado."""
        normalized = format.lower().lstrip(".")
        if normalized not in self.SUPPORTED_FORMATS:
            raise UnsupportedExportFormat(f"Formato não suportado: {format}")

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
                ExportBookmarksUseCase._neutralize_formula(value)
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
            add_date = item.add_date or ""
            lines.append(f"| {title} | `{url}` | {folder} | {add_date} |")
        return "\n".join(lines) + "\n"

    @staticmethod
    def _neutralize_formula(value: str) -> str:
        return f"'{value}" if value.lstrip().startswith(("=", "+", "-", "@")) else value
