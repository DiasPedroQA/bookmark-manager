"""Backend/src/domain/filesystem.py.

Modelo puro de arquivos e exceções de filesystem.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime


class DomainError(Exception):
    """Erro base do domínio."""


class InvalidPath(DomainError):  # noqa: N818
    """Caminho malformado."""


class PathTraversal(DomainError):  # noqa: N818
    """Tentativa de sair da raiz do sandbox."""


class FileNotFound(DomainError):  # noqa: N818
    """Caminho não existe."""


class AccessDenied(DomainError):  # noqa: N818
    """Permissão negada."""


class NotADirectory(DomainError):  # noqa: N818
    """Era esperado um diretório."""


class IsADirectory(DomainError):  # noqa: N818
    """Era esperado um arquivo."""


class SymlinkEscape(DomainError):  # noqa: N818
    """Symlink aponta para fora da raiz."""


@dataclass(frozen=True)
class Path:
    """Caminho relativo normalizado dentro da raiz de arquivos."""

    raw: str

    def __post_init__(self) -> None:
        """Normaliza e valida o caminho."""
        if not isinstance(self.raw, str):
            raise InvalidPath("caminho deve ser texto")
        if not self.raw:
            raise InvalidPath("caminho vazio")
        if "\x00" in self.raw:
            raise InvalidPath("null byte no caminho")
        if "\\" in self.raw:
            raise InvalidPath("use '/' como separador")
        if self.raw.startswith("/"):
            raise InvalidPath("caminho deve ser relativo")
        if len(self.raw) >= 2 and self.raw[1] == ":" and self.raw[0].isalpha():
            raise InvalidPath("caminho deve ser relativo")

        segments = [part for part in self.raw.split("/") if part not in ("", ".")]
        if ".." in segments:
            raise PathTraversal("caminho tenta sair da raiz")
        object.__setattr__(self, "raw", "/".join(segments) if segments else ".")

    @property
    def is_root(self) -> bool:
        """Indica se representa a raiz."""
        return self.raw == "."

    @property
    def name(self) -> str:
        """Retorna o último componente ou '.' na raiz."""
        return "." if self.is_root else self.raw.rsplit("/", maxsplit=1)[-1]

    @property
    def parent(self) -> Path | None:
        """Retorna o diretório pai."""
        if self.is_root:
            return None
        segments = self.raw.split("/")
        return Path(".") if len(segments) == 1 else Path("/".join(segments[:-1]))

    def join(self, segment: str) -> Path:
        """Concatena um único componente válido."""
        if not segment or "/" in segment or "\\" in segment or "\x00" in segment:
            raise InvalidPath("segmento inválido")
        if segment in {".", ".."}:
            raise InvalidPath("segmento inválido")
        return Path(segment if self.is_root else f"{self.raw}/{segment}")

    def resolve_within(self, root: str) -> str:
        """Retorna o caminho absoluto léxico dentro da raiz."""
        if not root:
            raise InvalidPath("raiz vazia")
        canonical_root = "/" + root.lstrip("/") if root.startswith("/") else root
        canonical_root = canonical_root.rstrip("/") or "/"
        result = canonical_root if self.is_root else f"{canonical_root.rstrip('/')}/{self.raw}"

        stack: list[str] = []
        for segment in result.split("/"):
            if segment in ("", "."):
                if not stack and segment == "" and result.startswith("/"):
                    stack.append("")
                continue
            if segment == "..":
                if len(stack) <= 1:
                    raise PathTraversal("caminho tenta sair da raiz")
                stack.pop()
                continue
            stack.append(segment)

        normalized = "/".join(stack)
        if result.startswith("/") and not normalized.startswith("/"):
            normalized = f"/{normalized}"
        return normalized or "/"

    def __str__(self) -> str:
        """Representa o caminho normalizado."""
        return self.raw


@dataclass(frozen=True)
class FileEntry:
    """Metadados de uma entrada de filesystem."""

    name: str
    path: Path
    size_bytes: int
    is_symlink: bool
    modified_at: datetime
    is_dir: bool = False

    def __post_init__(self) -> None:
        """Valida metadados essenciais."""
        if not self.name:
            raise InvalidPath("nome vazio")
        if self.size_bytes < 0:
            raise InvalidPath("tamanho não pode ser negativo")
        if self.modified_at.tzinfo is None:
            raise InvalidPath("modified_at deve possuir timezone")


@dataclass(frozen=True)
class Directory:
    """Diretório e suas entradas."""

    path: Path
    entries: tuple[FileEntry, ...]


class FileSystemPort(ABC):
    """Porta mínima de filesystem."""

    @abstractmethod
    def list_dir(self, path: Path) -> Directory:
        """Lista um diretório dentro da sandbox."""

    @abstractmethod
    def stat(self, path: Path) -> FileEntry:
        """Obtém metadados de uma entrada."""
