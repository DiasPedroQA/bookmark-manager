"""Criação e materialização da raiz concreta do sandbox."""

from pathlib import Path as StdlibPath

from src.domain.arquivos.exceptions.file_errors import NotADirectory


class FilesystemSandbox:
    """Representa o diretório raiz absoluto usado pelo adapter."""

    def __init__(self, root: StdlibPath) -> None:
        """Recebe o caminho concreto configurado pela aplicação."""
        self._root: StdlibPath = root.expanduser().resolve()

    @property
    def root(self) -> str:
        """Retorna o root absoluto canônico sem barra final."""
        return str(self._root)

    def ensure_ready(self) -> None:
        """Cria o root ou valida que ele já seja um diretório."""
        if self._root.exists() and not self._root.is_dir():
            raise NotADirectory(f"Raiz não é diretório: {self._root}")
        self._root.mkdir(parents=True, exist_ok=True)
