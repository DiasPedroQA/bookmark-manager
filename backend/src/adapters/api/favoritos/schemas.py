"""Schemas Pydantic da API de favoritos."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from src.application.favoritos.dtos.import_result_dto import ImportResultDTO


class BookmarkSchema(BaseModel):
    """Formato público de um favorito importado."""

    model_config = ConfigDict(frozen=True, from_attributes=False)

    titulo: str
    url: str
    add_date: str | None = None
    caminho_da_pasta: tuple[str, ...] = ()


class ImportResultSchema(BaseModel):
    """Resultado público da importação."""

    model_config = ConfigDict(frozen=True, from_attributes=False)

    total: int
    bookmarks: list[BookmarkSchema]

    @classmethod
    def from_dto(cls, dto: ImportResultDTO) -> ImportResultSchema:
        """Converte DTO puro em resposta HTTP."""
        return cls(
            total=len(dto.bookmarks),
            bookmarks=[
                BookmarkSchema(
                    titulo=bookmark.title,
                    url=bookmark.url,
                    add_date=bookmark.add_date,
                    caminho_da_pasta=bookmark.folder_path,
                )
                for bookmark in dto.bookmarks
            ],
        )
