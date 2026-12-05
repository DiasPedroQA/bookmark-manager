"""
Endpoints de exploração do sistema de arquivos.
"""

from pathlib import Path

from fastapi import APIRouter

from backend.app.services.filesystem_service import list_directories, list_html_files

router = APIRouter(
    prefix="/api/filesystem",
    tags=["filesystem"]
)


@router.get(path="/folders")
def folders(path: str) -> list[Path]:
    """
    Lista diretórios.
    """

    return list_directories(path)


@router.get(path="/files")
def files(path: str) -> list[dict[str, str]]:
    """
    Lista arquivos HTML.
    """

    return list_html_files(path)
