"""Backend/tests/fakes.py.

Fake de filesystem para testes de aplicação.
"""

from datetime import UTC, datetime

from src.domain.filesystem import (
    Directory,
    FileEntry,
    FileNotFound,
    FileSystemPort,
    NotADirectory,
    Path,
)


class InMemoryFileSystem(FileSystemPort):  # pylint: disable=too-many-branches
    """Implementação em memória da porta de filesystem."""

    def __init__(self) -> None:
        """Inicializa diretórios e arquivos vazios."""
        self._directories = {"."}
        self._files: dict[str, tuple[int, bool]] = {}

    def add_dir(self, path: str) -> None:
        """Adiciona um diretório."""
        self._directories.add(Path(path).raw)

    def add_file(self, path: str, size: int = 0) -> None:
        """Adiciona um arquivo."""
        self._files[Path(path).raw] = (size, False)

    def add_symlink(self, path: str, size: int = 0) -> None:
        """Adiciona um symlink."""
        self._files[Path(path).raw] = (size, True)

    def list_dir(self, path: Path) -> Directory:  # pylint: disable=too-many-branches
        """Lista filhos diretos."""
        if path.raw not in self._directories:
            if path.raw in self._files:
                raise NotADirectory(f"{path.raw} não é diretório")
            raise FileNotFound(f"{path.raw} não existe")

        entries: list[FileEntry] = []
        prefix = "." if path.is_root else f"{path.raw}/"
        for directory in self._directories:
            if directory in ("", ".", path.raw):
                continue
            parent = directory if path.is_root and "/" not in directory else None
            if not path.is_root and directory.startswith(prefix):
                remainder = directory[len(prefix) :]
                if "/" not in remainder:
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
                if "/" in raw_file:
                    continue
                name = raw_file
                entry_path = Path(name)
            else:
                if not raw_file.startswith(prefix):
                    continue
                remainder = raw_file[len(prefix) :]
                if "/" in remainder:
                    continue
                name = remainder
                entry_path = Path(raw_file)
            entries.append(
                FileEntry(
                    name=name,
                    path=entry_path,
                    size_bytes=size,
                    is_symlink=is_symlink,
                    modified_at=datetime.now(UTC),
                )
            )
        return Directory(path=path, entries=tuple(entries))

    def stat(self, path: Path) -> FileEntry:
        """Retorna metadados em memória."""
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
