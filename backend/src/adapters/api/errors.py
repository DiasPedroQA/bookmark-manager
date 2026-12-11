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

    register(InvalidPath, 400, "invalid_path")
    register(PathTraversal, 400, "path_traversal")
    register(FileNotFound, 404, "not_found")
    register(NotADirectory, 400, "not_a_directory")
    register(IsADirectory, 400, "is_a_directory")
    register(AccessDenied, 403, "access_denied")
    register(SymlinkEscape, 403, "symlink_escape")
