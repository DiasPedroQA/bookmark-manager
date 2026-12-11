"""Router REST de favoritos."""

from fastapi import APIRouter, HTTPException, Request, Response, UploadFile

from src.adapters.api.favoritos.export_schemas import ExportBookmarksSchema
from src.adapters.api.favoritos.schemas import ImportResultSchema
from src.application.favoritos.use_cases.export_bookmarks import (
    BookmarkExportItem,
    ExportBookmarksUseCase,
    UnsupportedExportFormat,
)
from src.application.favoritos.use_cases.import_bookmarks import (
    BookmarkFileTooLarge,
    ImportBookmarksUseCase,
    InvalidBookmarkFile,
)

router = APIRouter(prefix="/bookmarks", tags=["favoritos"])


@router.post("/import", response_model=ImportResultSchema)
async def import_bookmarks(request: Request, file: UploadFile) -> ImportResultSchema:
    """Importa HTML sem persistir favoritos."""
    content = await file.read()
    try:
        dto = ImportBookmarksUseCase().execute(
            filename=file.filename or "",
            content=content,
            max_upload_bytes=request.app.state.settings.max_upload_bytes,
        )
    except InvalidBookmarkFile as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except BookmarkFileTooLarge as error:
        raise HTTPException(status_code=413, detail=str(error)) from error
    return ImportResultSchema.from_dto(dto)


@router.post("/export")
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
        content = ExportBookmarksUseCase().execute(
            bookmarks=items,
            format=payload.format,
        )
    except UnsupportedExportFormat as error:
        raise HTTPException(status_code=400, detail=str(error)) from error

    normalized = payload.format.lower().lstrip(".")
    media_type = "text/csv" if normalized == "csv" else "text/markdown"
    if normalized == "json":
        media_type = "application/json"
    return Response(content=content, media_type=media_type)
