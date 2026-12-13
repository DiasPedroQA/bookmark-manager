"""Backend/src/adapters/api.py.

Schemas, dependências e routers HTTP da aplicação.
"""

from __future__ import annotations

from typing import cast

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request, Response, UploadFile
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict

from src.application.bookmarks import (
    BookmarkExportItem,
    BookmarkFileTooLarge,
    ExportBookmarks,
    ImportBookmarks,
    InvalidBookmarkFile,
    UnsupportedExportFormat,
)
from src.application.filesystem import DirectoryListing, ListDirectory
from src.domain.filesystem import (
    AccessDenied,
    FileNotFound,
    InvalidPath,
    IsADirectory,
    NotADirectory,
    PathTraversal,
    SymlinkEscape,
)


class FileInfoSchema(BaseModel):
    """Formato público de uma entrada."""

    model_config = ConfigDict(frozen=True, from_attributes=False)

    name: str
    relative_path: str
    size_bytes: int
    is_dir: bool
    is_symlink: bool
    modified_at_iso: str


class DirectoryListingSchema(BaseModel):
    """Resultado público de uma listagem."""

    model_config = ConfigDict(frozen=True, from_attributes=False)

    path: str
    entries: list[FileInfoSchema]
    total: int

    @classmethod
    def from_dto(cls, dto: DirectoryListing) -> DirectoryListingSchema:
        """Converte um DTO de aplicação."""
        return cls(
            path=dto.path,
            entries=[
                FileInfoSchema(
                    name=entry.name,
                    relative_path=entry.relative_path,
                    size_bytes=entry.size_bytes,
                    is_dir=entry.is_dir,
                    is_symlink=entry.is_symlink,
                    modified_at_iso=entry.modified_at_iso,
                )
                for entry in dto.entries
            ],
            total=dto.total,
        )


class BookmarkSchema(BaseModel):
    """Formato público de um favorito."""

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


class ExportBookmarkSchema(BaseModel):
    """Favorito informado para exportação."""

    model_config = ConfigDict(frozen=True)

    titulo: str
    url: str
    add_date: str | None = None
    caminho_da_pasta: tuple[str, ...] = ()


class ExportBookmarksSchema(BaseModel):
    """Pedido de exportação."""

    model_config = ConfigDict(frozen=True)

    format: str = "json"
    bookmarks: tuple[ExportBookmarkSchema, ...] = ()


def get_list_directory(request: Request) -> ListDirectory:
    """Obtém o use case publicado no container da aplicação."""
    return cast(ListDirectory, request.app.state.container.list_directory)


health_router = APIRouter(tags=["saúde"])


@health_router.get("/healthz")
def healthz() -> dict[str, str]:
    """Indica que o processo responde."""
    return {"status": "ok"}


@health_router.get("/readyz")
def readyz(request: Request) -> dict[str, str | bool]:
    """Indica estado de prontidão e modo da UI."""
    return {"status": "ok", "ui_enabled": bool(request.app.state.settings.ui_enabled)}


files_router = APIRouter(prefix="/arquivos", tags=["arquivos"])


@files_router.get("", response_model=DirectoryListingSchema)
def list_directory(
    path: str = ".",
    use_case: ListDirectory = Depends(get_list_directory),  # noqa: B008
) -> DirectoryListingSchema:
    """Lista uma pasta relativa à raiz."""
    return DirectoryListingSchema.from_dto(use_case.execute(path))


bookmarks_router = APIRouter(prefix="/bookmarks", tags=["favoritos"])


@bookmarks_router.post("/import", response_model=ImportResultSchema)
async def import_bookmarks(request: Request, file: UploadFile) -> ImportResultSchema:
    """Importa HTML sem persistir favoritos."""
    content = await file.read()
    try:
        result = ImportBookmarks().execute(
            filename=file.filename or "",
            content=content,
            max_upload_bytes=request.app.state.settings.max_upload_bytes,
        )
    except InvalidBookmarkFile as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except BookmarkFileTooLarge as error:
        raise HTTPException(status_code=413, detail=str(error)) from error
    return ImportResultSchema(
        total=len(result.bookmarks),
        bookmarks=[
            BookmarkSchema(
                titulo=bookmark.title,
                url=bookmark.url,
                add_date=bookmark.add_date,
                caminho_da_pasta=bookmark.folder_path,
            )
            for bookmark in result.bookmarks
        ],
    )


@bookmarks_router.post("/export")
def export_bookmarks(payload: ExportBookmarksSchema) -> Response:
    """Exporta favoritos em JSON, CSV ou Markdown."""
    items = tuple(
        BookmarkExportItem(
            title=bookmark.titulo,
            url=bookmark.url,
            add_date=bookmark.add_date,
            folder_path=bookmark.caminho_da_pasta,
        )
        for bookmark in payload.bookmarks
    )
    try:
        content = ExportBookmarks().execute(
            bookmarks=items,
            export_format=payload.format,
        )
    except UnsupportedExportFormat as error:
        raise HTTPException(status_code=400, detail=str(error)) from error

    normalized = payload.format.lower().lstrip(".")
    media_type = (
        "application/json"
        if normalized == "json"
        else "text/csv"
        if normalized == "csv"
        else "text/markdown"
    )
    return Response(content=content, media_type=media_type)


def register_error_handlers(app: FastAPI) -> None:
    """Mapeia exceções de domínio para respostas HTTP."""

    def register(exception_type: type[Exception], status_code: int, code: str) -> None:
        async def handler(request: Request, error: Exception) -> JSONResponse:
            del request
            return JSONResponse(
                status_code=status_code, content={"error": code, "detail": str(error)}
            )

        app.add_exception_handler(exception_type, handler)

    register(InvalidPath, 400, "invalid_path")
    register(PathTraversal, 400, "path_traversal")
    register(FileNotFound, 404, "not_found")
    register(NotADirectory, 400, "not_a_directory")
    register(IsADirectory, 400, "is_a_directory")
    register(AccessDenied, 403, "access_denied")
    register(SymlinkEscape, 403, "symlink_escape")
