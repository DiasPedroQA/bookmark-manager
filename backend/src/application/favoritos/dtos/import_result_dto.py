"""DTOs puros da importação de favoritos."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ImportedBookmarkDTO:
    """Bookmark serializável produzido pelo caso de uso."""

    title: str
    url: str
    add_date: str | None
    folder_path: tuple[str, ...]


@dataclass(frozen=True)
class ImportResultDTO:
    """Resultado puro da importação."""

    bookmarks: tuple[ImportedBookmarkDTO, ...]
