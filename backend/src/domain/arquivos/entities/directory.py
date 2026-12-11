"""Entidade de diretório no domínio."""

from dataclasses import dataclass

from src.domain.arquivos.entities.file import FileEntry
from src.domain.arquivos.value_objects.path import Path


@dataclass(frozen=True)
class Directory:
    """Representação de um diretório e suas entradas."""

    path: Path
    entries: tuple[FileEntry, ...]

    def __post_init__(self) -> None:
        """Valida a representação imutável das entradas."""
        # Garante que entries seja uma tupla.
        if not isinstance(self.entries, tuple):
            raise TypeError("entries deve ser uma tupla")
