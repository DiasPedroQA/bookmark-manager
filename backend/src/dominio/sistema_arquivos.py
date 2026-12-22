"""Regras puras de caminhos e metadados de arquivos."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime


class ErroDeDominio(Exception):  # noqa: N818
    """Erro base do domínio de arquivos."""


class CaminhoInvalido(ErroDeDominio):
    """Caminho malformado."""


class TentativaDeSairDaRaiz(ErroDeDominio):
    """Caminho tentou escapar da raiz permitida."""


class CaminhoInexistente(ErroDeDominio):
    """Caminho não existe."""


class AcessoNegado(ErroDeDominio):
    """Leitura ou execução foi negada pelo sistema operacional."""


class CaminhoEsperadoDiretorio(ErroDeDominio):
    """Era esperado um diretório, mas o caminho é outro tipo."""


class LinkSimbolicoForaDaRaiz(ErroDeDominio):
    """Link simbólico aponta para fora da raiz permitida."""


@dataclass(frozen=True)
class CaminhoRelativo:
    """Caminho relativo normalizado."""

    caminho_bruto: str

    def __post_init__(self) -> None:
        """Valida e normaliza o caminho."""
        if not isinstance(self.caminho_bruto, str):
            raise CaminhoInvalido("caminho deve ser texto")
        if not self.caminho_bruto:
            raise CaminhoInvalido("caminho vazio")
        if "\x00" in self.caminho_bruto:
            raise CaminhoInvalido("caminho não pode conter byte nulo")
        if "\\" in self.caminho_bruto:
            raise CaminhoInvalido("use '/' como separador")
        if self.caminho_bruto.startswith("/"):
            raise CaminhoInvalido("caminho deve ser relativo")
        if (
            len(self.caminho_bruto) >= 2
            and self.caminho_bruto[1] == ":"
            and self.caminho_bruto[0].isalpha()
        ):
            raise CaminhoInvalido("caminho deve ser relativo")

        segmentos: list[str] = [
            segmento for segmento in self.caminho_bruto.split("/") if segmento not in ("", ".")
        ]
        if ".." in segmentos:
            raise TentativaDeSairDaRaiz("caminho tenta sair da raiz")

        object.__setattr__(
            self,
            "caminho_bruto",
            "/".join(segmentos) if segmentos else ".",
        )

    @property
    def eh_raiz(self) -> bool:
        """Indica se o caminho representa a raiz."""
        return self.caminho_bruto == "."

    @property
    def nome(self) -> str:
        """Retorna o último componente do caminho."""
        return "." if self.eh_raiz else self.caminho_bruto.rsplit("/", maxsplit=1)[-1]

    def resolver_dentro_da_raiz(self, raiz: str) -> str:
        """Resolve o caminho léxico dentro da raiz absoluta."""
        if not raiz:
            raise CaminhoInvalido("raiz vazia")

        raiz_canonica: str = "/" + raiz.lstrip("/") if raiz.startswith("/") else raiz
        raiz_canonica = raiz_canonica.rstrip("/") or "/"
        resultado: str = (
            raiz_canonica if self.eh_raiz else f"{raiz_canonica.rstrip('/')}/{self.caminho_bruto}"
        )

        pilha: list[str] = []
        for segmento in resultado.split("/"):
            if segmento in ("", "."):
                if not pilha and segmento == "" and resultado.startswith("/"):
                    pilha.append("")
                continue
            if segmento == "..":
                if len(pilha) <= 1:
                    raise TentativaDeSairDaRaiz("caminho tenta sair da raiz")
                pilha.pop()
                continue
            pilha.append(segmento)

        normalizado: str = "/".join(pilha)
        if resultado.startswith("/") and not normalizado.startswith("/"):
            normalizado = f"/{normalizado}"
        return normalizado or "/"

    def __str__(self) -> str:
        """Representa o caminho normalizado."""
        return self.caminho_bruto


@dataclass(frozen=True)
class EntradaArquivo:
    """Metadados de uma entrada de arquivo ou diretório."""

    nome: str
    caminho_arquivo: CaminhoRelativo
    tamanho_bytes: int
    eh_link_simbolico: bool
    data_modificacao: datetime
    eh_pasta: bool = False

    def __post_init__(self) -> None:
        """Valida metadados essenciais."""
        if not self.nome:
            raise CaminhoInvalido("nome vazio")
        if self.tamanho_bytes < 0:
            raise CaminhoInvalido("tamanho não pode ser negativo")
        if self.data_modificacao.tzinfo is None:
            raise CaminhoInvalido("data_modificacao deve possuir timezone")


@dataclass(frozen=True)
class Diretorio:
    """Diretório e suas entradas."""

    caminho_pasta: CaminhoRelativo
    itens_filhos: tuple[EntradaArquivo, ...]


class PortaSistemaArquivos(ABC):
    """Porta mínima de filesystem."""

    @abstractmethod
    def listar_diretorio(self, caminho_pasta: CaminhoRelativo) -> Diretorio:
        """Lista um diretório dentro da raiz permitida."""
