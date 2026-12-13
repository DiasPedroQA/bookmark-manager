"""Backend/src/application/filesystem.py.

DTO e caso de uso de listagem de arquivos.
"""

from dataclasses import dataclass

from src.domain.filesystem import FileSystemPort, Path


@dataclass(frozen=True)
class FileInfo:
    """Entrada serializável de uma listagem."""

    name: str
    relative_path: str
    size_bytes: int
    is_dir: bool
    is_symlink: bool
    modified_at_iso: str


@dataclass(frozen=True)
class DirectoryListing:
    """Resultado serializável de uma listagem."""

    path: str
    entries: tuple[FileInfo, ...]
    total: int


class ListDirectory:
    """Lista um diretório e aplica a ordenação de apresentação."""

    def __init__(self, fs: FileSystemPort) -> None:
        """Recebe a porta de filesystem."""
        self._fs = fs

    def execute(self, raw_path: str) -> DirectoryListing:
        """Lista o caminho relativo à raiz configurada."""
        path = Path(raw_path)
        directory = self._fs.list_dir(path)
        ordered = sorted(
            directory.entries,
            key=lambda entry: (not entry.is_dir, entry.name.casefold(), entry.name),
        )
        entries = tuple(
            FileInfo(
                name=entry.name,
                relative_path=entry.path.raw,
                size_bytes=entry.size_bytes,
                is_dir=entry.is_dir,
                is_symlink=entry.is_symlink,
                modified_at_iso=entry.modified_at.isoformat(),
            )
            for entry in ordered
        )
        return DirectoryListing(path=directory.path.raw, entries=entries, total=len(entries))
