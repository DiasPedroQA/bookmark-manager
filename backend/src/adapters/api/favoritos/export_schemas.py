"""Schemas Pydantic da exportação de favoritos."""

from pydantic import BaseModel, ConfigDict


class ExportBookmarkSchema(BaseModel):
    """Favorito informado pelo cliente para exportação."""

    model_config = ConfigDict(frozen=True)

    titulo: str
    url: str
    add_date: str | None = None
    caminho_da_pasta: tuple[str, ...] = ()


class ExportBookmarksSchema(BaseModel):
    """Pedido de exportação textual."""

    model_config = ConfigDict(frozen=True)

    format: str = "json"
    bookmarks: tuple[ExportBookmarkSchema, ...] = ()
