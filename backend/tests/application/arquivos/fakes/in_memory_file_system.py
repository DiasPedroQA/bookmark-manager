"""backend/tests/application/arquivos/fakes/in_memory_file_system.py.

Sistema de arquivos em memória usado pelos testes de aplicação.
"""

from datetime import UTC, datetime

from src.domain.arquivos.entities.directory import Directory
from src.domain.arquivos.entities.file import FileEntry
from src.domain.arquivos.exceptions.file_errors import (
    FileNotFound,
    NotADirectory,
)
from src.domain.arquivos.ports.file_system_port import FileSystemPort
from src.domain.arquivos.value_objects.path import Path


class InMemoryFileSystem(FileSystemPort):
    """Implementa a porta sem tocar disco."""

    def __init__(
        self,
        initial: dict[str, list[tuple[str, int, bool]]] | None = None,
    ) -> None:
        """Inicializa diretórios e arquivos em um mapa."""
        self._directories: set[str] = {"."}
        self._files: dict[str, tuple[int, bool]] = {}
        for raw_directory, entries in (initial or {}).items():
            self.add_dir(raw_directory)
            for name, size, is_symlink in entries:
                if size >= 0:
                    file_path = f"{raw_directory.rstrip('.')}/{name}".replace("//", "/")
                    if is_symlink:
                        self.add_symlink(file_path, size)
                    else:
                        self.add_file(file_path, size)

    def add_dir(self, path: str) -> None:
        """Adiciona um diretório ao mapa."""
        normalized: str = Path(path).raw
        self._directories.add(normalized)

    def add_file(self, path: str, size: int = 0) -> None:
        """Adiciona um arquivo ao mapa."""
        normalized: str = Path(path).raw
        self._files[normalized] = (size, False)

    def add_symlink(self, path: str, size: int = 0) -> None:
        """Adiciona um symlink ao mapa."""
        normalized: str = Path(path).raw
        self._files[normalized] = (size, True)

    def list_dir(self, path: Path) -> Directory:
        """Lista somente os filhos diretos do diretório."""
        if path.raw not in self._directories:
            if path.raw in self._files:
                raise NotADirectory(f"{path.raw} não é diretório")
            raise FileNotFound(f"{path.raw} não existe")

        entries: list[FileEntry] = []
        prefix: str = "." if path.is_root else f"{path.raw}/"
        for raw_directory in self._directories:
            if raw_directory in [".", path.raw]:
                continue
            if path.is_root:
                parent: str = (
                    raw_directory if "/" not in raw_directory else raw_directory.split("/", 1)[0]
                )
            else:
                if not raw_directory.startswith(prefix):
                    continue
                remainder: str = raw_directory[len(prefix) :]
                if "/" in remainder:
                    continue
                parent = remainder
            if parent:
                entry_path = Path(parent if path.is_root else f"{path.raw}/{parent}")
                entries.append(
                    FileEntry(
                        name=entry_path.name,
                        path=entry_path,
                        size_bytes=0,
                        is_symlink=False,
                        modified_at=datetime.now(UTC),
                        is_dir=True,
                    )
                )

        for raw_file, (size, is_symlink) in self._files.items():
            if path.is_root:
                if "/" not in raw_file:
                    name: str = raw_file
                else:
                    continue
            else:
                if not raw_file.startswith(prefix):
                    continue
                remainder = raw_file[len(prefix) :]
                if "/" in remainder:
                    continue
                name = remainder
            entries.append(
                FileEntry(
                    name=name,
                    path=Path(raw_file),
                    size_bytes=size,
                    is_symlink=is_symlink,
                    modified_at=datetime.now(UTC),
                )
            )
        return Directory(path=path, entries=tuple(entries))

    def stat(self, path: Path) -> FileEntry:
        """Retorna metadados de arquivo ou diretório em memória."""
        if path.raw in self._files:
            size, is_symlink = self._files[path.raw]
            return FileEntry(
                name=path.name,
                path=path,
                size_bytes=size,
                is_symlink=is_symlink,
                modified_at=datetime.now(UTC),
            )
        if path.raw in self._directories:
            return FileEntry(
                name=path.name,
                path=path,
                size_bytes=0,
                is_symlink=False,
                modified_at=datetime.now(UTC),
                is_dir=True,
            )
        raise FileNotFound(f"{path.raw} não existe")
