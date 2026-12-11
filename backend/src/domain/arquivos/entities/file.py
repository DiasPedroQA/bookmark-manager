"""Entidade de arquivo no domínio."""

from dataclasses import dataclass
from datetime import datetime

from src.domain.arquivos.exceptions.file_errors import InvalidPath
from src.domain.arquivos.value_objects.path import Path


@dataclass(frozen=True)
class FileEntry:
    """Metadados de um arquivo ou entrada de diretório."""

    name: str
    path: Path
    size_bytes: int
    is_symlink: bool
    modified_at: datetime
    is_dir: bool = False

    def __post_init__(self) -> None:
        """Valida metadados da entrada."""
        if not self.name:
            raise InvalidPath("nome vazio")
        if self.size_bytes < 0:
            raise InvalidPath("tamanho não pode ser negativo")
        if self.modified_at.tzinfo is None:
            raise InvalidPath("modified_at deve possuir timezone")
