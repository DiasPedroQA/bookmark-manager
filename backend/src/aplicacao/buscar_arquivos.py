"""Caso de uso: buscar arquivos na pasta configurada."""

from collections.abc import Iterable
from typing import Protocol

from src.dominio.busca import CriterioDeBusca


class LocalizadorDeArquivos(Protocol):
    """Porta que encontra arquivos conforme um critério."""

    def localizar(self, criterio: CriterioDeBusca) -> Iterable[str]:
        """Produz os caminhos dos arquivos encontrados."""
        ...


class BuscarArquivos:
    """Busca arquivos e devolve os caminhos em ordem alfabética."""

    def __init__(self, localizador: LocalizadorDeArquivos) -> None:
        """Recebe o localizador por injeção."""
        self._localizador: LocalizadorDeArquivos = localizador

    def executar(self, criterio: CriterioDeBusca) -> list[str]:
        """Executa a busca."""
        return sorted(self._localizador.localizar(criterio))
