"""Backend/src/infrastructure/container.py.

Composição concreta das dependências da aplicação.
"""

from dataclasses import dataclass
from pathlib import Path as StdlibPath

from src.application.filesystem import ListDirectory
from src.infrastructure.config import Settings, get_settings
from src.infrastructure.filesystem import FilesystemSandbox, PathlibFileSystemAdapter


@dataclass(frozen=True)
class Container:
    """Dependências compartilhadas."""

    settings: Settings
    list_directory: ListDirectory


def get_container(settings: Settings | None = None) -> Container:
    """Cria e conecta os adapters concretos."""
    resolved = settings or get_settings()
    sandbox = FilesystemSandbox(StdlibPath(resolved.filesystem_root))
    sandbox.ensure_ready()
    filesystem = PathlibFileSystemAdapter(sandbox)
    return Container(settings=resolved, list_directory=ListDirectory(filesystem))
