"""Caso de uso de listagem de diretório."""

from src.application.arquivos.dtos.directory_listing_dto import (
    DirectoryListingDTO,
    FileInfoDTO,
)
from src.domain.arquivos.entities.directory import Directory
from src.domain.arquivos.entities.file import FileEntry
from src.domain.arquivos.ports.file_system_port import FileSystemPort
from src.domain.arquivos.value_objects.path import Path


class ListDirectoryUseCase:
    """Lista uma pasta aplicando as regras de apresentação do domínio."""

    def __init__(self, fs: FileSystemPort) -> None:
        """Recebe a porta de sistema de arquivos."""
        self._fs: FileSystemPort = fs

    def execute(self, raw_path: str) -> DirectoryListingDTO:
        """Lista o diretório relativo ao sandbox."""
        path = Path(raw_path)
        directory: Directory = self._fs.list_dir(path)
        ordered: list[FileEntry] = sorted(
            directory.entries,
            key=lambda entry: (not entry.is_dir, entry.name.casefold(), entry.name),
        )
        entries: tuple[FileInfoDTO, ...] = tuple(
            FileInfoDTO(
                name=entry.name,
                relative_path=entry.path.raw,
                size_bytes=entry.size_bytes,
                is_dir=entry.is_dir,
                is_symlink=entry.is_symlink,
                modified_at_iso=entry.modified_at.isoformat(),
            )
            for entry in ordered
        )
        return DirectoryListingDTO(
            path=directory.path.raw,
            entries=entries,
            total=len(entries),
        )
