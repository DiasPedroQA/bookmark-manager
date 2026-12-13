"""Backend/src/infrastructure/filesystem.py.

Adapter pathlib e sandbox concreto do filesystem.
"""

from __future__ import annotations

import os
from datetime import UTC, datetime
from pathlib import Path as StdlibPath

from src.domain.filesystem import (
    AccessDenied,
    Directory,
    FileEntry,
    FileNotFound,
    FileSystemPort,
    NotADirectory,
    Path,
    SymlinkEscape,
)


class FilesystemSandbox:
    """Raiz absoluta preparada para uso pelo adapter."""

    def __init__(self, root: StdlibPath) -> None:
        """Recebe a raiz concreta configurada."""
        self._root = root.expanduser().resolve()

    @property
    def root(self) -> str:
        """Retorna a raiz absoluta."""
        return str(self._root)

    def ensure_ready(self) -> None:
        """Cria a raiz ou valida que ela é um diretório."""
        if self._root.exists() and not self._root.is_dir():
            raise NotADirectory(f"Raiz não é diretório: {self._root}")
        self._root.mkdir(parents=True, exist_ok=True)


class PathlibFileSystemAdapter(FileSystemPort):
    """Único adapter concreto que conhece pathlib e os."""

    def __init__(self, sandbox: FilesystemSandbox) -> None:
        """Recebe a sandbox preparada."""
        self._sandbox = sandbox

    def list_dir(self, path: Path) -> Directory:
        """Lista entradas visíveis dentro da raiz."""
        absolute = path.resolve_within(self._sandbox.root)
        real = os.path.realpath(absolute)
        self._reject_escape(real)
        try:
            with os.scandir(real) as entries:
                materialized = list(entries)
        except FileNotFoundError as error:
            raise FileNotFound(f"{path.raw} não existe") from error
        except NotADirectoryError as error:
            raise NotADirectory(f"{path.raw} não é diretório") from error
        except PermissionError as error:
            raise AccessDenied(f"Sem acesso a {path.raw}") from error

        result: list[FileEntry] = []
        for entry in materialized:
            try:
                entry_real = os.path.realpath(entry.path)
                if entry.is_symlink() and not self._is_within(entry_real):
                    continue
                metadata = entry.stat(follow_symlinks=True)
                relative = (
                    StdlibPath(entry.path).absolute().relative_to(StdlibPath(self._sandbox.root))
                )
                relative_domain = Path(relative.as_posix())
            except (FileNotFoundError, PermissionError, ValueError):
                continue
            result.append(
                FileEntry(
                    name=entry.name,
                    path=relative_domain,
                    size_bytes=metadata.st_size,
                    is_symlink=entry.is_symlink(),
                    modified_at=datetime.fromtimestamp(metadata.st_mtime, UTC),
                    is_dir=entry.is_dir(follow_symlinks=True),
                )
            )
        return Directory(path=path, entries=tuple(result))

    def stat(self, path: Path) -> FileEntry:
        """Obtém metadados de uma entrada segura."""
        absolute = path.resolve_within(self._sandbox.root)
        real = os.path.realpath(absolute)
        self._reject_escape(real)
        try:
            metadata = os.stat(real, follow_symlinks=True)
        except FileNotFoundError as error:
            raise FileNotFound(f"{path.raw} não existe") from error
        except PermissionError as error:
            raise AccessDenied(f"Sem acesso a {path.raw}") from error
        return FileEntry(
            name=path.name,
            path=path,
            size_bytes=metadata.st_size,
            is_symlink=StdlibPath(absolute).is_symlink(),
            modified_at=datetime.fromtimestamp(metadata.st_mtime, UTC),
            is_dir=os.path.isdir(real),
        )

    def _reject_escape(self, real: str) -> None:
        if not self._is_within(real):
            raise SymlinkEscape("caminho aponta para fora da raiz")

    def _is_within(self, real: str) -> bool:
        return real == self._sandbox.root or real.startswith(f"{self._sandbox.root}{os.sep}")
