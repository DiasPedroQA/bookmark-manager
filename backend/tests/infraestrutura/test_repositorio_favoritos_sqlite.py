"""Testes do adapter SQLite do repositório de favoritos."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from src.dominio.modelo_favoritos import (
    Favorito,
    FiltrosFavorito,
    Icone,
)
from src.infraestrutura.repositorio_favoritos_sqlite import (
    AdaptadorRepositorioFavoritosSQLite,
)


def _fav(
    url: str = "https://ex.com/a",
    *,
    titulo: str = "t",
    data_adicao: str | None = None,
    modificado_em: str | None = None,
    caminho_da_pasta: tuple[str, ...] = (),
    etiquetas: tuple[str, ...] = (),
    icone: Icone | None = None,
) -> Favorito:
    """Atalho para construir ``Favorito`` com defaults neutros."""
    return Favorito(
        titulo=titulo,
        url=url,
        data_adicao=data_adicao,
        modificado_em=modificado_em,
        caminho_da_pasta=caminho_da_pasta,
        etiquetas=etiquetas,
        icone=icone,
    )


class TestPreparar:
    """Criação de pasta e schema."""

    def test_cria_pasta_pai(self, tmp_path: Path) -> None:
        """``preparar`` cria diretórios intermediários do caminho do banco."""
        alvo = tmp_path / "sub" / "dir" / "fav.db"
        AdaptadorRepositorioFavoritosSQLite(alvo).preparar()
        assert alvo.is_file()

    def test_idempotente(self, tmp_path: Path) -> None:
        """Chamar ``preparar`` duas vezes não levanta erro."""
        r = AdaptadorRepositorioFavoritosSQLite(tmp_path / "fav.db")
        r.preparar()
        r.preparar()  # não deve levantar


class TestSalvar:
    """Persistência inicial."""

    def test_atribui_id(self, repo: AdaptadorRepositorioFavoritosSQLite) -> None:
        """``salvar`` devolve o favorito com ``id_favorito`` preenchido."""
        salvo = repo.salvar(_fav())
        assert salvo.id_favorito is not None
        assert salvo.id_favorito > 0

    def test_url_canonica_unica(self, repo: AdaptadorRepositorioFavoritosSQLite) -> None:
        """Duas URLs com mesma canônica violam o ``UNIQUE`` do banco."""
        repo.salvar(_fav("https://ex.com/a"))
        with pytest.raises(sqlite3.IntegrityError):
            repo.salvar(_fav("https://ex.com/a"))

    def test_urls_malformadas_multiplas(self, repo: AdaptadorRepositorioFavoritosSQLite) -> None:
        """Várias URLs malformadas coexistem (``url_canonica = NULL``)."""
        repo.salvar(_fav("javascript:void(0)"))
        repo.salvar(_fav("javascript:void(0)"))
        assert repo.contar(FiltrosFavorito()) == 2


class TestPersistencia:
    """Persistência entre instâncias (mesmo arquivo)."""

    def test_sobrevive_a_reabertura(self, tmp_path: Path) -> None:
        """Dados gravados por uma instância são lidos por outra no mesmo arquivo."""
        caminho = tmp_path / "fav.db"
        r1 = AdaptadorRepositorioFavoritosSQLite(caminho)
        r1.preparar()
        salvo = r1.salvar(_fav("https://ex.com/a"))

        r2 = AdaptadorRepositorioFavoritosSQLite(caminho)
        lido = r2.obter(salvo.id_favorito)
        assert lido is not None
        assert lido.url == "https://ex.com/a"


class TestRoundtrip:
    """Todos os campos sobrevivem à gravação e leitura."""

    def test_todos_os_campos(self, repo: AdaptadorRepositorioFavoritosSQLite) -> None:
        """Campos escalares, tupla, BLOB e id são preservados."""
        icone = Icone(mime="image/png", dados=b"\x89PNG\r\n")
        original = _fav(
            "https://ex.com/a",
            titulo="Meu",
            data_adicao="1700000000",
            modificado_em="1700000001",
            caminho_da_pasta=("P", "S"),
            etiquetas=("x", "y"),
            icone=icone,
        )
        salvo = repo.salvar(original)
        lido = repo.obter(salvo.id_favorito)
        assert lido is not None
        assert lido.titulo == "Meu"
        assert lido.url == "https://ex.com/a"
        assert lido.data_adicao == "1700000000"
        assert lido.modificado_em == "1700000001"
        assert lido.caminho_da_pasta == ("P", "S")
        assert lido.etiquetas == ("x", "y")
        assert lido.icone is not None
        assert lido.icone.mime == "image/png"
        assert lido.icone.dados == b"\x89PNG\r\n"
        assert lido.id_favorito == salvo.id_favorito


class TestObter:
    """Consulta por id."""

    def test_existente(self, repo: AdaptadorRepositorioFavoritosSQLite) -> None:
        """Id existente devolve o favorito."""
        salvo = repo.salvar(_fav())
        assert repo.obter(salvo.id_favorito) is not None

    def test_inexistente(self, repo: AdaptadorRepositorioFavoritosSQLite) -> None:
        """Id inexistente devolve ``None``."""
        assert repo.obter(999) is None


class TestObterPorUrlCanonica:
    """Consulta por URL canônica."""

    def test_encontra(self, repo: AdaptadorRepositorioFavoritosSQLite) -> None:
        """URL canônica existente é encontrada."""
        repo.salvar(_fav("https://ex.com/a"))
        assert repo.obter_por_url_canonica("https://ex.com/a") is not None

    def test_inexistente(self, repo: AdaptadorRepositorioFavoritosSQLite) -> None:
        """URL canônica inexistente devolve ``None``."""
        assert repo.obter_por_url_canonica("https://nao-existe.com") is None

    def test_ignorar_id(self, repo: AdaptadorRepositorioFavoritosSQLite) -> None:
        """``ignorar_id`` exclui o próprio favorito da busca."""
        a = repo.salvar(_fav("https://ex.com/a"))
        assert repo.obter_por_url_canonica("https://ex.com/a", ignorar_id=a.id_favorito) is None
        assert repo.obter_por_url_canonica("https://ex.com/a", ignorar_id=999) is not None


class TestListarVazio:
    """Listagem sem dados."""

    def test_vazio(self, repo: AdaptadorRepositorioFavoritosSQLite) -> None:
        """Sem registros, ``listar`` devolve lista vazia."""
        assert repo.listar(FiltrosFavorito()) == []


class TestOrdenacao:
    """As 8 ordenações suportadas."""

    def test_data_asc_desc(self, repo: AdaptadorRepositorioFavoritosSQLite) -> None:
        """``data_asc``/``data_desc`` ordenam por ``data_adicao``."""
        repo.salvar(_fav("https://ex.com/1", data_adicao="1700000000"))
        repo.salvar(_fav("https://ex.com/2", data_adicao="1600000000"))
        asc = [f.url for f in repo.listar(FiltrosFavorito(ordenacao="data_asc"))]
        desc = [f.url for f in repo.listar(FiltrosFavorito(ordenacao="data_desc"))]
        assert asc == ["https://ex.com/2", "https://ex.com/1"]
        assert desc == ["https://ex.com/1", "https://ex.com/2"]

    def test_titulo_asc_case_insensitive(self, repo: AdaptadorRepositorioFavoritosSQLite) -> None:
        """``titulo_asc`` ignora caixa (usa ``LOWER``)."""
        repo.salvar(_fav("https://ex.com/1", titulo="Zebra"))
        repo.salvar(_fav("https://ex.com/2", titulo="abelha"))
        asc = [f.titulo for f in repo.listar(FiltrosFavorito(ordenacao="titulo_asc"))]
        assert asc == ["abelha", "Zebra"]

    def test_url_asc(self, repo: AdaptadorRepositorioFavoritosSQLite) -> None:
        """``url_asc`` ordena por URL."""
        repo.salvar(_fav("https://ex.com/b"))
        repo.salvar(_fav("https://ex.com/a"))
        asc = [f.url for f in repo.listar(FiltrosFavorito(ordenacao="url_asc"))]
        assert asc == ["https://ex.com/a", "https://ex.com/b"]

    def test_pasta_asc(self, repo: AdaptadorRepositorioFavoritosSQLite) -> None:
        """``pasta_asc`` ordena por caminho serializado."""
        repo.salvar(_fav("https://ex.com/1", caminho_da_pasta=("Z",)))
        repo.salvar(_fav("https://ex.com/2", caminho_da_pasta=("A",)))
        asc = [f.url for f in repo.listar(FiltrosFavorito(ordenacao="pasta_asc"))]
        assert asc == ["https://ex.com/2", "https://ex.com/1"]


class TestFiltros:
    """Filtros de ``FiltrosFavorito``."""

    def test_texto_por_titulo(self, repo: AdaptadorRepositorioFavoritosSQLite) -> None:
        """``texto`` casa em ``titulo``."""
        repo.salvar(_fav("https://ex.com/1", titulo="banana"))
        repo.salvar(_fav("https://ex.com/2", titulo="maçã"))
        r = repo.listar(FiltrosFavorito(texto="ban"))
        assert [f.titulo for f in r] == ["banana"]

    def test_texto_por_url(self, repo: AdaptadorRepositorioFavoritosSQLite) -> None:
        """``texto`` casa em ``url``."""
        repo.salvar(_fav("https://ex.com/banana", titulo="A"))
        repo.salvar(_fav("https://ex.com/outro", titulo="B"))
        r = repo.listar(FiltrosFavorito(texto="banana"))
        assert [f.titulo for f in r] == ["A"]

    def test_texto_por_etiqueta(self, repo: AdaptadorRepositorioFavoritosSQLite) -> None:
        """``texto`` casa em ``etiquetas``."""
        repo.salvar(_fav("https://ex.com/1", etiquetas=("banana",)))
        r = repo.listar(FiltrosFavorito(texto="banana"))
        assert len(r) == 1

    def test_texto_por_pasta(self, repo: AdaptadorRepositorioFavoritosSQLite) -> None:
        """``texto`` casa em ``caminho_da_pasta``."""
        repo.salvar(_fav("https://ex.com/1", caminho_da_pasta=("banana",)))
        r = repo.listar(FiltrosFavorito(texto="banana"))
        assert len(r) == 1

    def test_tag_exata(self, repo: AdaptadorRepositorioFavoritosSQLite) -> None:
        """``tag`` casa apenas a etiqueta inteira, não pedaço."""
        repo.salvar(_fav("https://ex.com/1", etiquetas=("t1", "t2")))
        repo.salvar(_fav("https://ex.com/2", etiquetas=("t1",)))
        repo.salvar(_fav("https://ex.com/3", etiquetas=("t1x",)))
        r = repo.listar(FiltrosFavorito(tag="t1"))
        assert len(r) == 2

    def test_pasta_exata(self, repo: AdaptadorRepositorioFavoritosSQLite) -> None:
        """``pasta="P"`` casa exatamente ``P``."""
        repo.salvar(_fav("https://ex.com/1", caminho_da_pasta=("P",)))
        r = repo.listar(FiltrosFavorito(pasta="P"))
        assert len(r) == 1

    def test_pasta_subpasta(self, repo: AdaptadorRepositorioFavoritosSQLite) -> None:
        """``pasta="P"`` casa também subpastas ``P/S``."""
        repo.salvar(_fav("https://ex.com/1", caminho_da_pasta=("P", "S")))
        r = repo.listar(FiltrosFavorito(pasta="P"))
        assert len(r) == 1

    def test_pasta_nao_casa_parcial(self, repo: AdaptadorRepositorioFavoritosSQLite) -> None:
        """``pasta="P"`` não casa ``Pa``."""
        repo.salvar(_fav("https://ex.com/1", caminho_da_pasta=("Pa",)))
        assert repo.listar(FiltrosFavorito(pasta="P")) == []


class TestPaginacao:
    """``limite`` e ``deslocamento``."""

    def test_limite(self, repo: AdaptadorRepositorioFavoritosSQLite) -> None:
        """``limite`` corta o resultado no tamanho pedido."""
        for i in range(5):
            repo.salvar(_fav(f"https://ex.com/{i}"))
        r = repo.listar(FiltrosFavorito(limite=2))
        assert len(r) == 2

    def test_deslocamento(self, repo: AdaptadorRepositorioFavoritosSQLite) -> None:
        """``deslocamento`` pula os primeiros N."""
        for i in range(5):
            repo.salvar(_fav(f"https://ex.com/{i}"))
        r1 = repo.listar(FiltrosFavorito(ordenacao="url_asc"))
        r2 = repo.listar(FiltrosFavorito(ordenacao="url_asc", deslocamento=2))
        assert [f.url for f in r2] == [f.url for f in r1[2:]]


class TestContar:
    """``contar`` ignora paginação."""

    def test_contar_ignora_limite(self, repo: AdaptadorRepositorioFavoritosSQLite) -> None:
        """``contar`` retorna o total filtrado, ignorando ``limite``."""
        for i in range(5):
            repo.salvar(_fav(f"https://ex.com/{i}"))
        assert repo.contar(FiltrosFavorito(limite=2)) == 5

    def test_contar_aplica_filtro(self, repo: AdaptadorRepositorioFavoritosSQLite) -> None:
        """``contar`` respeita filtros de texto."""
        repo.salvar(_fav("https://ex.com/1", titulo="banana"))
        repo.salvar(_fav("https://ex.com/2", titulo="maçã"))
        assert repo.contar(FiltrosFavorito(texto="ban")) == 1


class TestAtualizar:
    """Update por id."""

    def test_ok(self, repo: AdaptadorRepositorioFavoritosSQLite) -> None:
        """Atualizar id existente reflete no banco."""
        salvo = repo.salvar(_fav("https://ex.com/a", titulo="Antes"))
        atualizado = repo.atualizar(
            Favorito(
                titulo="Depois",
                url="https://ex.com/a",
                id_favorito=salvo.id_favorito,
            )
        )
        assert atualizado is not None
        lido = repo.obter(salvo.id_favorito)
        assert lido is not None
        assert lido.titulo == "Depois"

    def test_id_inexistente(self, repo: AdaptadorRepositorioFavoritosSQLite) -> None:
        """Atualizar id inexistente devolve ``None``."""
        f = Favorito(titulo="X", url="https://ex.com/x", id_favorito=999)
        assert repo.atualizar(f) is None

    def test_sem_id(self, repo: AdaptadorRepositorioFavoritosSQLite) -> None:
        """Atualizar sem ``id_favorito`` levanta ``ValueError``."""
        with pytest.raises(ValueError):
            repo.atualizar(Favorito(titulo="X", url="https://ex.com/x"))

    def test_colisao_url_canonica(self, repo: AdaptadorRepositorioFavoritosSQLite) -> None:
        """Atualizar URL para colidir com outro favorito viola ``UNIQUE``."""
        repo.salvar(_fav("https://ex.com/a"))
        b = repo.salvar(_fav("https://ex.com/b"))
        with pytest.raises(sqlite3.IntegrityError):
            repo.atualizar(
                Favorito(
                    titulo=b.titulo,
                    url="https://ex.com/a",
                    id_favorito=b.id_favorito,
                )
            )


class TestRemover:
    """Delete por id."""

    def test_existente(self, repo: AdaptadorRepositorioFavoritosSQLite) -> None:
        """Remover id existente devolve ``True`` e some do banco."""
        salvo = repo.salvar(_fav())
        assert repo.remover(salvo.id_favorito) is True
        assert repo.obter(salvo.id_favorito) is None

    def test_inexistente(self, repo: AdaptadorRepositorioFavoritosSQLite) -> None:
        """Remover id inexistente devolve ``False``."""
        assert repo.remover(999) is False
