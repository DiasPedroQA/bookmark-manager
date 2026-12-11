"""Entidade de domínio de favoritos."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Bookmark:
    """Um favorito exportado por um navegador."""

    title: str
    url: str
    add_date: str | None = None
    folder_path: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        """Valida os dados essenciais do favorito."""
        if not self.url:
            raise ValueError("url vazia")
