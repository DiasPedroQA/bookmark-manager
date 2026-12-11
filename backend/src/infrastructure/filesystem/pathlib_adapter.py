"""Adaptador de filesystem baseado em pathlib e os."""

from __future__ import annotations

import os
from datetime import UTC, datetime
from pathlib import Path as StdlibPath

from src.domain.arquivos.entities.directory import Directory
from src.domain.arquivos.entities.file import FileEntry
from src.domain.arquivos.exceptions.file_errors import (
    AccessDenied,
    FileNotFound,
    NotADirectory,
    SymlinkEscape,
)
from src.domain.arquivos.ports.file_system_port import FileSystemPort
from src.domain.arquivos.value_objects.path import Path
from src.infrastructure.filesystem.sandbox import FilesystemSandbox


class PathlibFileSystemAdapter(FileSystemPort):
    """Único adapter concreto que conhece pathlib e os."""

    def __init__(self, sandbox: FilesystemSandbox) -> None:
        """Recebe a raiz já preparada do sandbox."""
        self._sandbox: FilesystemSandbox = sandbox

    def list_dir(self, path: Path) -> Directory:
        """Lista entradas visíveis dentro da raiz do sandbox."""
        absolute: str = Path(path.raw).resolve_within(self._sandbox.root)
        real: str = os.path.realpath(absolute)
        self._reject_escape(real)

        try:
            with os.scandir(real) as entries:
                materialized = [entry for entry in entries]
        except FileNotFoundError as error:
            raise FileNotFound(f"{path.raw} não existe") from error
        except NotADirectoryError as error:
            raise NotADirectory(f"{path.raw} não é diretório") from error
        except PermissionError as error:
            raise AccessDenied(f"Sem acesso a {path.raw}") from error

        result: list[FileEntry] = []
        for entry in materialized:
            try:
                entry_real: str = os.path.realpath(entry.path)
                if entry.is_symlink() and not self._is_within(entry_real):
                    continue
                metadata: os.stat_result = entry.stat(follow_symlinks=True)
                relative: StdlibPath = (
                    StdlibPath(entry.path).absolute().relative_to(StdlibPath(self._sandbox.root))
                )
                relative_domain = Path(relative.as_posix())
            except (FileNotFoundError, PermissionError):
                continue
            except ValueError:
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
        """Obtém metadados de uma entrada segura dentro da raiz."""
        absolute: str = Path(path.raw).resolve_within(self._sandbox.root)
        real: str = os.path.realpath(absolute)
        self._reject_escape(real)
        is_symlink: bool = StdlibPath(absolute).is_symlink()

        try:
            metadata: os.stat_result = os.stat(real, follow_symlinks=True)
        except FileNotFoundError as error:
            raise FileNotFound(f"{path.raw} não existe") from error
        except PermissionError as error:
            raise AccessDenied(f"Sem acesso a {path.raw}") from error

        return FileEntry(
            name=path.name,
            path=path,
            size_bytes=metadata.st_size,
            is_symlink=is_symlink,
            modified_at=datetime.fromtimestamp(metadata.st_mtime, UTC),
            is_dir=os.path.isdir(real),
        )

    def _reject_escape(self, real: str) -> None:
        if not self._is_within(real):
            raise SymlinkEscape("caminho aponta para fora da raiz")

    def _is_within(self, real: str) -> bool:
        return real == self._sandbox.root or real.startswith(f"{self._sandbox.root}{os.sep}")
