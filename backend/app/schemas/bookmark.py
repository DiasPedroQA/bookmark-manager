"""Schemas Pydantic de entrada/saída para bookmarks."""

from pydantic import BaseModel, ConfigDict, Field


class BookmarkImportadoSchema(BaseModel):
    """Bookmark extraído de um arquivo HTML exportado do navegador."""

    model_config = ConfigDict(frozen=True)

    titulo: str
    url: str
    add_date: str
    caminho_da_pasta: list[str] = Field(default_factory=list)


class ImportResultadoSchema(BaseModel):
    """Resultado agregado de uma importação de bookmarks."""

    model_config = ConfigDict(frozen=True)

    total: int
    bookmarks: list[BookmarkImportadoSchema]
