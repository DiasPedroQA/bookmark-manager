"""Travessia do sistema de arquivos."""

import os
import stat
from collections.abc import Iterator
from pathlib import Path

from src.dominio.busca import CriterioDeBusca


def _e_oculto(entrada: os.DirEntry[str]) -> bool:
    """Oculto por prefixo '.' ou, no Windows, por atributo."""
    if entrada.name.startswith("."):
        return True
    if os.name != "nt":
        return False
    atributos = getattr(entrada.stat(follow_symlinks=False), "st_file_attributes", 0)
    return bool(atributos & stat.FILE_ATTRIBUTE_HIDDEN)


class LocalizadorLocal:
    """Busca em profundidade, ignorando ocultos, links e ilegíveis."""

    def __init__(self, raiz: Path) -> None:
        """Define a pasta onde buscar."""
        self._raiz = raiz

    def localizar(self, criterio: CriterioDeBusca) -> Iterator[str]:
        """Percorre a raiz com pilha explícita, sem recursão."""
        pilha: list[tuple[str, int]] = [(str(self._raiz), 0)]
        while pilha:
            pasta, profundidade = pilha.pop()
            try:
                with os.scandir(pasta) as iterador:
                    entradas: list[os.DirEntry[str]] = list(iterador)
            except OSError:
                if profundidade == 0:
                    raise
                continue
            for entrada in entradas:
                try:
                    if _e_oculto(entrada):
                        continue
                    if entrada.is_dir(follow_symlinks=False):
                        if profundidade < criterio.profundidade_maxima:
                            pilha.append((entrada.path, profundidade + 1))
                    elif entrada.is_file(follow_symlinks=False) and criterio.corresponde(
                        entrada.name
                    ):
                        yield Path(entrada.path).as_posix()
                except OSError:
                    continue
