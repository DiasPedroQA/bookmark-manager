"""Value object puro para caminhos relativos ao sandbox."""

from __future__ import annotations

from dataclasses import dataclass

from src.domain.arquivos.exceptions.file_errors import InvalidPath, PathTraversal


@dataclass(frozen=True)
class Path:
    """Caminho relativo normalizado dentro de um filesystem sandbox."""

    raw: str

    def __post_init__(self) -> None:
        """Normaliza e valida o caminho informado."""
        if not isinstance(self.raw, str):
            raise InvalidPath("caminho deve ser texto")
        if self.raw == "":
            raise InvalidPath("caminho vazio")
        if "\x00" in self.raw:
            raise InvalidPath("null byte no caminho")
        if "\\" in self.raw:
            raise InvalidPath("use '/' como separador")
        if self.raw.startswith("/"):
            raise InvalidPath("caminho deve ser relativo")
        if len(self.raw) >= 2 and self.raw[1] == ":" and self.raw[0].isalpha():
            raise InvalidPath("caminho deve ser relativo")

        segments: list[str] = [
            segment for segment in self.raw.split("/") if segment not in ("", ".")
        ]
        if ".." in segments:
            raise PathTraversal("caminho tenta sair da raiz")

        normalized: str = "/".join(segments) if segments else "."
        object.__setattr__(self, "raw", normalized)

    def join(self, segment: str) -> Path:
        """Concatena um único componente já validado."""
        if not segment or "/" in segment or "\\" in segment:
            raise InvalidPath("segmento inválido")
        if "\x00" in segment:
            raise InvalidPath("null byte no caminho")
        if segment in (".", ".."):
            raise InvalidPath("segmento inválido")
        combined: str = "." if self.is_root else f"{self.raw}/{segment}"
        return Path(segment if self.is_root else combined)

    @property
    def parent(self) -> Path | None:
        """Retorna o pai imediato ou None na raiz."""
        if self.is_root:
            return None
        segments: list[str] = self.raw.split("/")
        if len(segments) == 1:
            return Path(".")
        return Path("/".join(segments[:-1]))

    @property
    def name(self) -> str:
        """Retorna o último componente ou '.' para a raiz."""
        if self.is_root:
            return "."
        return self.raw.rsplit("/", maxsplit=1)[-1]

    @property
    def is_root(self) -> bool:
        """Indica se o caminho representa a raiz do sandbox."""
        return self.raw == "."

    def resolve_within(self, root: str) -> str:
        """Retorna o absoluto lexical seguro dentro de root."""
        if not root:
            raise InvalidPath("raiz vazia")
        canonical_root: str = "/" + root.lstrip("/") if root.startswith("/") else root
        canonical_root = canonical_root.rstrip("/") or "/"
        result: str = canonical_root if self.is_root else f"{canonical_root.rstrip('/')}/{self.raw}"

        segments: list[str] = result.split("/")
        stack: list[str] = []
        for segment in segments:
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

        normalized: str = "/".join(stack)
        if result.startswith("/") and not normalized.startswith("/"):
            normalized = f"/{normalized}"
        if normalized == "":
            normalized = "/"
        return normalized

    def __str__(self) -> str:
        """Representação textual do caminho normalizado."""
        return self.raw

    def __repr__(self) -> str:
        """Representação técnica do caminho normalizado."""
        return f"Path(raw={self.raw!r})"
