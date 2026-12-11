"""Router REST de favoritos."""

from fastapi import APIRouter, HTTPException, Request, UploadFile

from src.adapters.api.favoritos.schemas import ImportResultSchema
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
