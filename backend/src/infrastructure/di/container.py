"""Ponto central de composição de dependências."""

from dataclasses import dataclass
from pathlib import Path as StdlibPath

from src.application.arquivos.use_cases.list_directory import ListDirectoryUseCase
from src.infrastructure.config.settings import Settings, get_settings
from src.infrastructure.filesystem.pathlib_adapter import PathlibFileSystemAdapter
from src.infrastructure.filesystem.sandbox import FilesystemSandbox


@dataclass(frozen=True)
class Container:
    """Dependências compartilhadas pela aplicação."""

    settings: Settings
    list_directory_uc: ListDirectoryUseCase


def get_settings_dependency() -> Settings:
    """Entrega settings sem que adapters conheçam o container concreto."""
    return get_settings()


def get_container(settings: Settings | None = None) -> Container:
    """Cria o container de composição da aplicação."""
    resolved_settings: Settings = settings or get_settings()
    sandbox = FilesystemSandbox(StdlibPath(resolved_settings.filesystem_root))
    sandbox.ensure_ready()
    filesystem = PathlibFileSystemAdapter(sandbox)
    return Container(
        settings=resolved_settings,
        list_directory_uc=ListDirectoryUseCase(filesystem),
    )
