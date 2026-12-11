"""Porta abstrata para operações de sistema de arquivos."""

from abc import ABC, abstractmethod

from src.domain.arquivos.entities.directory import Directory
from src.domain.arquivos.entities.file import FileEntry
from src.domain.arquivos.value_objects.path import Path


class FileSystemPort(ABC):
    """Contrato de leitura do sistema de arquivos."""

    @abstractmethod
    def list_dir(self, path: Path) -> Directory:
        """Lista um diretório; exige que a sandbox seja respeitada."""

    @abstractmethod
    def stat(self, path: Path) -> FileEntry:
        """Obtém metadados de uma entrada existente."""
