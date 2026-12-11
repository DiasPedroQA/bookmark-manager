"""Dependências dos endpoints HTTP."""

from typing import Any, cast

from fastapi import Request

from src.application.arquivos.use_cases.list_directory import ListDirectoryUseCase


def get_list_directory_uc(request: Request) -> ListDirectoryUseCase:
    """Obtém o use case publicado pelo container no estado da aplicação."""
    container: Any = request.app.state.container
    return cast(ListDirectoryUseCase, container.list_directory_uc)
