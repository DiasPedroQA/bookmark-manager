"""Registro dos erros de domínio como respostas HTTP."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from src.domain.arquivos.exceptions.file_errors import (
    AccessDenied,
    FileNotFound,
    InvalidPath,
    IsADirectory,
    NotADirectory,
    PathTraversal,
    SymlinkEscape,
)


def register_error_handlers(app: FastAPI) -> None:
    """Mapeia exceções de domínio sem expor detalhes absolutos."""

    def register(
        exception_type: type[Exception],
        status_code: int,
        error_code: str,
    ) -> None:
        async def handler(request: Request, error: Exception) -> JSONResponse:
            del request
            return JSONResponse(
                status_code=status_code,
                content={"error": error_code, "detail": str(error)},
            )

        app.add_exception_handler(exception_type, handler)

    register(exception_type=InvalidPath, status_code=400, error_code="invalid_path")
    register(exception_type=PathTraversal, status_code=400, error_code="path_traversal")
    register(exception_type=FileNotFound, status_code=404, error_code="not_found")
    register(exception_type=NotADirectory, status_code=400, error_code="not_a_directory")
    register(exception_type=IsADirectory, status_code=400, error_code="is_a_directory")
    register(exception_type=AccessDenied, status_code=403, error_code="access_denied")
    register(exception_type=SymlinkEscape, status_code=403, error_code="symlink_escape")
