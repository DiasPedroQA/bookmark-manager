"""Router REST da funcionalidade de arquivos."""

from fastapi import APIRouter, Depends

from src.adapters.api.arquivos.schemas import DirectoryListingSchema
from src.adapters.api.dependencies import get_list_directory_uc
from src.application.arquivos.use_cases.list_directory import ListDirectoryUseCase

router = APIRouter(prefix="/arquivos", tags=["arquivos"])


@router.get("", response_model=DirectoryListingSchema)
def list_directory(
    path: str = ".",
    use_case: ListDirectoryUseCase = Depends(get_list_directory_uc),  # noqa: B008
) -> DirectoryListingSchema:
    """Lista o conteúdo de uma pasta relativa ao sandbox."""
    return DirectoryListingSchema.from_dto(use_case.execute(path))
