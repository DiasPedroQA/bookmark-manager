"""Endpoints de exploração do sistema de arquivos."""

from pathlib import Path

from fastapi import APIRouter, HTTPException

from backend.app.services.filesystem_service import list_directories, list_html_files

router = APIRouter(prefix="/api/filesystem", tags=["filesystem"])


@router.get(path="/folders")
def folders(path: str) -> list[str]:
    """Lista diretórios contidos em `path`."""
    if not Path(path).is_dir():
        raise HTTPException(status_code=400, detail=f"Não é um diretório: {path}")
    return [str(diretorio) for diretorio in list_directories(path)]


@router.get(path="/files")
def files(path: str) -> list[dict[str, str]]:
    """Lista arquivos HTML contidos em `path`."""
    if not Path(path).is_dir():
        raise HTTPException(status_code=400, detail=f"Não é um diretório: {path}")
    return list_html_files(path)
