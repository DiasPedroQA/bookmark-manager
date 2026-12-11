"""Router REST de favoritos."""

from fastapi import APIRouter, HTTPException, Request, Response, UploadFile

from src.adapters.api.favoritos.export_schemas import ExportBookmarksSchema
from src.adapters.api.favoritos.schemas import ImportResultSchema
from src.application.favoritos.dtos.import_result_dto import ImportResultDTO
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


@router.post(path="/import", response_model=ImportResultSchema)
async def import_bookmarks(request: Request, file: UploadFile) -> ImportResultSchema:
    """Importa HTML sem persistir favoritos."""
    content: bytes = await file.read()
    try:
        dto: ImportResultDTO = ImportBookmarksUseCase().execute(
            filename=file.filename or "",
            content=content,
            max_upload_bytes=request.app.state.settings.max_upload_bytes,
        )
    except InvalidBookmarkFile as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except BookmarkFileTooLarge as error:
        raise HTTPException(status_code=413, detail=str(error)) from error
    return ImportResultSchema.from_dto(dto)


@router.post(path="/export")
def export_bookmarks(payload: ExportBookmarksSchema) -> Response:
    """Exporta favoritos em JSON, CSV ou Markdown."""
    items: tuple[BookmarkExportItem, ...] = tuple(
        BookmarkExportItem(
            title=bookmark.titulo,
            url=bookmark.url,
            add_date=bookmark.add_date,
            folder_path=bookmark.caminho_da_pasta,
        )
        for bookmark in payload.bookmarks
    )
    try:
        content: str = ExportBookmarksUseCase().execute(
            bookmarks=items,
            export_format=payload.format,
        )
    except UnsupportedExportFormat as error:
        raise HTTPException(status_code=400, detail=str(error)) from error

    normalized: str = payload.format.lower().lstrip(".")
    media_type: str
    if normalized == "json":
        media_type = "application/json"
    elif normalized == "csv":
        media_type = "text/csv"
    else:
        media_type = "text/markdown"
    return Response(content=content, media_type=media_type)
