"""Fakes em memória e fixtures compartilhadas pelos testes de aplicação."""

from __future__ import annotations

from dataclasses import replace

import pytest

from src.dominio.modelo_favoritos import (
    Favorito,
    FiltrosFavorito,
    PortaRepositorioFavoritos,
)
from src.dominio.sistema_arquivos import (
    CaminhoInexistente,
    CaminhoRelativo,
    Diretorio,
    PortaSistemaArquivos,
)


class RepositorioFavoritosEmMemoria(PortaRepositorioFavoritos):
    """Implementação em memória da porta de favoritos."""

    def __init__(self) -> None:
        """Inicializa dicionário interno e contador de ids."""
        self._itens: dict[int, Favorito] = {}
        self._proximo_id = 1

    def salvar(self, favorito: Favorito) -> Favorito:
        """Atribui novo id (como INSERT em SQLite) e armazena."""
        novo_id: int = self._proximo_id
        self._proximo_id += 1
        salvo: Favorito = replace(favorito, id_favorito=novo_id)
        self._itens[novo_id] = salvo
        return salvo

    def obter(self, id_favorito: int) -> Favorito | None:
        """Retorna por id."""
        return self._itens.get(id_favorito)

    def obter_por_url_canonica(
        self,
        url_canonica: str,
        *,
        ignorar_id: int | None = None,
    ) -> Favorito | None:
        """Procura por URL canônica, ignorando um id se informado."""
        return next(
            (
                f
                for f in self._itens.values()
                if (ignorar_id is None or f.id_favorito != ignorar_id)
                and f.url_canonica == url_canonica
            ),
            None,
        )

    def listar(self, filtros: FiltrosFavorito) -> list[Favorito]:
        """Filtra, ordena e aplica limite/deslocamento."""
        itens: list[Favorito] = self._filtrar(filtros)
        itens = self._ordenar(itens, ordenacao=filtros.ordenacao)
        if filtros.deslocamento:
            itens = itens[filtros.deslocamento :]
        if filtros.limite is not None:
            itens = itens[: filtros.limite]
        return itens

    def contar(self, filtros: FiltrosFavorito) -> int:
        """Conta os que satisfazem os filtros (sem paginação)."""
        return len(self._filtrar(filtros))

    def atualizar(self, favorito: Favorito) -> Favorito | None:
        """Atualiza se o id existir; caso contrário, ``None``."""
        if favorito.id_favorito is None or favorito.id_favorito not in self._itens:
            return None
        self._itens[favorito.id_favorito] = favorito
        return favorito

    def remover(self, id_favorito: int) -> bool:
        """Remove e devolve se algo foi removido."""
        return self._itens.pop(id_favorito, None) is not None

    # ------------------------------------------------------------------ #
    def _filtrar(self, filtros: FiltrosFavorito) -> list[Favorito]:
        resultado: list[Favorito] = []
        for f in self._itens.values():
            if filtros.texto and not self._bate_texto(f, termo=filtros.texto):
                continue
            if filtros.tag and filtros.tag not in f.etiquetas:
                continue
            if filtros.pasta and not self._bate_pasta(f, pasta=filtros.pasta):
                continue
            resultado.append(f)
        return resultado

    @staticmethod
    def _bate_texto(f: Favorito, termo: str) -> bool:
        t: str = termo.lower()
        campos: tuple[str, str, str, str] = (
            f.titulo,
            f.url,
            "," + ",".join(f.etiquetas) + "," if f.etiquetas else "",
            "/".join(f.caminho_da_pasta),
        )
        return any(t in c.lower() for c in campos)

    @staticmethod
    def _bate_pasta(f: Favorito, pasta: str) -> bool:
        caminho: str = "/".join(f.caminho_da_pasta)
        return caminho == pasta or caminho.startswith(f"{pasta}/")

    @staticmethod
    def _ordenar(itens: list[Favorito], ordenacao: str) -> list[Favorito]:
        if ordenacao == "data_desc":
            return sorted(
                itens,
                key=lambda f: (f.data_adicao or "", f.id_favorito or 0),
                reverse=True,
            )
        if ordenacao == "data_asc":
            return sorted(
                itens,
                key=lambda f: (f.data_adicao or "", f.id_favorito or 0),
            )
        if ordenacao == "titulo_asc":
            return sorted(itens, key=lambda f: (f.titulo.lower(), f.titulo))
        if ordenacao == "titulo_desc":
            return sorted(
                itens,
                key=lambda f: (f.titulo.lower(), f.titulo),
                reverse=True,
            )
        if ordenacao == "url_asc":
            return sorted(itens, key=lambda f: f.url.lower())
        if ordenacao == "url_desc":
            return sorted(itens, key=lambda f: f.url.lower(), reverse=True)
        if ordenacao == "pasta_asc":
            return sorted(
                itens,
                key=lambda f: ("/".join(f.caminho_da_pasta), f.titulo),
            )
        if ordenacao == "pasta_desc":
            return sorted(
                itens,
                key=lambda f: ("/".join(f.caminho_da_pasta), f.titulo),
                reverse=True,
            )
        raise ValueError(f"Ordenação inválida: {ordenacao}")


class PortaSistemaArquivosFake(PortaSistemaArquivos):
    """Porta fake configurável por teste."""

    def __init__(self) -> None:
        """Inicializa o mapa vazio de diretórios."""
        self._diretorios: dict[str, Diretorio] = {}

    def configurar(self, caminho: str, diretorio: Diretorio) -> None:
        """Registra um diretório devolvido para ``caminho``."""
        self._diretorios[caminho] = diretorio

    def listar_diretorio(self, caminho_pasta: CaminhoRelativo) -> Diretorio:
        """Devolve o diretório configurado ou levanta ``CaminhoInexistente``."""
        chave: str = caminho_pasta.caminho_bruto
        if chave not in self._diretorios:
            raise CaminhoInexistente(f"{chave} não existe")
        return self._diretorios[chave]


@pytest.fixture
def repo_em_memoria() -> RepositorioFavoritosEmMemoria:
    """Repositório de favoritos vazio, em memória."""
    return RepositorioFavoritosEmMemoria()


@pytest.fixture
def porta_fake() -> PortaSistemaArquivosFake:
    """Porta de filesystem vazia, configurável por teste."""
    return PortaSistemaArquivosFake()
