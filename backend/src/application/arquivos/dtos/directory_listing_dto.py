"""DTOs puros do caso de uso de listagem."""

from dataclasses import dataclass


@dataclass(frozen=True)
class FileInfoDTO:
    """Informação serializável de uma entrada."""

    name: str
    relative_path: str
    size_bytes: int
    is_dir: bool
    is_symlink: bool
    modified_at_iso: str


@dataclass(frozen=True)
class DirectoryListingDTO:
    """Resultado serializável da listagem de um diretório."""

    path: str
    entries: tuple[FileInfoDTO, ...]
    total: int
