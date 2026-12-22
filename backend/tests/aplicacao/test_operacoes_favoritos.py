# pylint: disable=line-too-long

"""Testes dos casos de uso de favoritos."""

from __future__ import annotations

import json

import pytest

from src.aplicacao.operacoes_favoritos import (
    ArquivoFavoritoInvalido,
    ArquivoFavoritoMuitoGrande,
    AtualizarFavorito,
    ExportarFavoritos,
    FavoritoNaoEncontrado,
    FormatoExportacaoNaoSuportado,
    ImportarFavoritos,
    ListarFavoritos,
    ObterFavorito,
    RemoverFavorito,
    ResultadoImportacao,
    ResultadoListagemFavoritos,
    UrlJaExiste,
)
from src.dominio.modelo_favoritos import (
    Favorito,
    FiltrosFavorito,
)
from tests.aplicacao.conftest import RepositorioFavoritosEmMemoria

_LIMITE = 10 * 1024 * 1024


def _html(*entradas: str) -> bytes:
    """Monta um HTML Netscape mínimo com as entradas fornecidas."""
    corpo: str = "".join(entradas)
    return f"<DL><p>{corpo}</DL><p>".encode()


class TestImportarFavoritos:
    """Casos de uso ``ImportarFavoritos.importar_html``."""

    def _uso(self, repo: RepositorioFavoritosEmMemoria) -> ImportarFavoritos:
        """Instancia o caso de uso apontando para ``repo``."""
        return ImportarFavoritos(repo)

    def test_rejeita_extensao_nao_html(self, repo_em_memoria: RepositorioFavoritosEmMemoria) -> None:
        """Extensão diferente de .html/.htm levanta ``ArquivoFavoritoInvalido``."""
        with pytest.raises(expected_exception=ArquivoFavoritoInvalido):
            self._uso(repo=repo_em_memoria).importar_html(
                nome_arquivo="f.txt",
                conteudo=b"x",
                tamanho_maximo_upload=_LIMITE,
            )

    def test_rejeita_sem_extensao(self, repo_em_memoria: RepositorioFavoritosEmMemoria) -> None:
        """Nome sem ponto levanta ``ArquivoFavoritoInvalido``."""
        with pytest.raises(expected_exception=ArquivoFavoritoInvalido):
            self._uso(repo=repo_em_memoria).importar_html(
                nome_arquivo="semextensao",
                conteudo=b"x",
                tamanho_maximo_upload=_LIMITE,
            )

    def test_rejeita_conteudo_vazio(self, repo_em_memoria: RepositorioFavoritosEmMemoria) -> None:
        """Conteúdo vazio levanta ``ArquivoFavoritoInvalido``."""
        with pytest.raises(expected_exception=ArquivoFavoritoInvalido):
            self._uso(repo=repo_em_memoria).importar_html(
                nome_arquivo="f.html",
                conteudo=b"",
                tamanho_maximo_upload=_LIMITE,
            )

    def test_rejeita_acima_do_limite(self, repo_em_memoria: RepositorioFavoritosEmMemoria) -> None:
        """Conteúdo maior que ``tamanho_maximo_upload`` levanta ``ArquivoFavoritoMuitoGrande``."""
        with pytest.raises(expected_exception=ArquivoFavoritoMuitoGrande):
            self._uso(repo=repo_em_memoria).importar_html(
                nome_arquivo="f.html",
                conteudo=b"a" * 101,
                tamanho_maximo_upload=100,
            )

    def test_rejeita_nao_utf8(self, repo_em_memoria: RepositorioFavoritosEmMemoria) -> None:
        """Bytes que não decodificam em UTF-8 levantam ``ArquivoFavoritoInvalido``."""
        with pytest.raises(expected_exception=ArquivoFavoritoInvalido):
            self._uso(repo=repo_em_memoria).importar_html(
                nome_arquivo="f.html",
                conteudo=b"\xff\xfe",
                tamanho_maximo_upload=_LIMITE,
            )

    @pytest.mark.parametrize(argnames="nome", argvalues=["f.html", "f.htm", "F.HTML", "f.Htm"])
    def test_aceita_html_e_htm_case_insensitive(
        self,
        repo_em_memoria: RepositorioFavoritosEmMemoria,
        nome: str,
    ) -> None:
        """Extensão é comparada sem diferenciar maiúsculas/minúsculas."""
        r: ResultadoImportacao = self._uso(repo=repo_em_memoria).importar_html(
            nome_arquivo=nome,
            conteudo=_html('<DT><A HREF="https://ex.com/a">A</A>'),
            tamanho_maximo_upload=_LIMITE,
        )
        assert r.novos == 1

    def test_importa_varios_novos(self, repo_em_memoria: RepositorioFavoritosEmMemoria) -> None:
        """URLs distintas geram novos registros e nada mesclado."""
        r: ResultadoImportacao = self._uso(repo=repo_em_memoria).importar_html(
            nome_arquivo="f.html",
            conteudo=_html(
                '<DT><A HREF="https://ex.com/a">A</A>',
                '<DT><A HREF="https://ex.com/b">B</A>',
            ),
            tamanho_maximo_upload=_LIMITE,
        )
        assert r.novos == 2
        assert r.mesclados == 0
        assert len(repo_em_memoria.listar(filtros=FiltrosFavorito())) == 2

    def test_dedup_dentro_do_mesmo_arquivo(self, repo_em_memoria: RepositorioFavoritosEmMemoria) -> None:
        """Duas URLs iguais no mesmo arquivo contam como 1 novo + 1 mesclado."""
        r: ResultadoImportacao = self._uso(repo=repo_em_memoria).importar_html(
            nome_arquivo="f.html",
            conteudo=_html(
                '<DT><A HREF="https://ex.com/a">A1</A>',
                '<DT><A HREF="https://ex.com/a" TAGS="tag1">A2</A>',
            ),
            tamanho_maximo_upload=_LIMITE,
        )
        assert r.novos == 1
        assert r.mesclados == 1
        assert len(repo_em_memoria.listar(filtros=FiltrosFavorito())) == 1
        # comportamento atual: resultado.favoritos tem 1 entrada por bookmark
        # do arquivo (original + mesclado), não deduplicado por id
        assert len(r.favoritos) == 2

    def test_dedup_contra_existente_no_repo(self, repo_em_memoria: RepositorioFavoritosEmMemoria) -> None:
        """URL já persistida é mesclada mantendo título do existente e data mais antiga."""
        repo_em_memoria.salvar(
            favorito=Favorito(
                titulo="Old",
                url="https://ex.com/a",
                data_adicao="1700000000",
                etiquetas=("old",),
            )
        )
        r: ResultadoImportacao = self._uso(repo=repo_em_memoria).importar_html(
            nome_arquivo="f.html",
            conteudo=_html('<DT><A HREF="https://ex.com/a" ADD_DATE="1600000000" TAGS="new">New</A>'),
            tamanho_maximo_upload=_LIMITE,
        )
        assert r.novos == 0
        assert r.mesclados == 1
        assert len(repo_em_memoria.listar(filtros=FiltrosFavorito())) == 1
        salvo: Favorito = repo_em_memoria.listar(filtros=FiltrosFavorito())[0]
        assert salvo.titulo == "Old"
        assert salvo.data_adicao == "1600000000"
        assert salvo.etiquetas == ("new", "old")

    def test_url_malformada_salva_sem_dedup(self, repo_em_memoria: RepositorioFavoritosEmMemoria) -> None:
        """URLs não canonicalizáveis são salvas sem tentativa de deduplicação."""
        r: ResultadoImportacao = self._uso(repo=repo_em_memoria).importar_html(
            nome_arquivo="f.html",
            conteudo=_html(
                '<DT><A HREF="javascript:void(0)">A1</A>',
                '<DT><A HREF="javascript:void(0)">A2</A>',
            ),
            tamanho_maximo_upload=_LIMITE,
        )
        assert r.novos == 2
        assert r.mesclados == 0
        assert len(repo_em_memoria.listar(filtros=FiltrosFavorito())) == 2

    def test_preserva_metadados(self, repo_em_memoria: RepositorioFavoritosEmMemoria) -> None:
        """ADD_DATE, LAST_MODIFIED, TAGS e ICON base64 são preservados."""
        html = (
            b"<DL><p>"
            b'<DT><A HREF="https://ex.com/a" ADD_DATE="1700000000" '
            b'LAST_MODIFIED="1700000001" TAGS="um,dois" '
            b'ICON="data:image/png;base64,UE5H">A</A>'
            b"</DL><p>"
        )
        r: ResultadoImportacao = self._uso(repo=repo_em_memoria).importar_html(
            nome_arquivo="f.html",
            conteudo=html,
            tamanho_maximo_upload=_LIMITE,
        )
        salvo: Favorito = repo_em_memoria.listar(filtros=FiltrosFavorito())[0]
        assert salvo.data_adicao == "1700000000"
        assert salvo.modificado_em == "1700000001"
        assert salvo.etiquetas == ("um", "dois")
        assert salvo.icone is not None
        assert salvo.icone.mime == "image/png"
        assert salvo.icone.dados == b"PNG"
        assert r.novos == 1


class TestListarFavoritos:
    """Casos de uso ``ListarFavoritos.listar``."""

    def test_delega_para_repo(self, repo_em_memoria: RepositorioFavoritosEmMemoria) -> None:
        """Listagem sem filtros devolve todos os favoritos do repositório."""
        repo_em_memoria.salvar(favorito=Favorito(titulo="A", url="https://ex.com/a"))
        repo_em_memoria.salvar(favorito=Favorito(titulo="B", url="https://ex.com/b"))
        r: ResultadoListagemFavoritos = ListarFavoritos(repo=repo_em_memoria).listar(filtros=FiltrosFavorito())
        assert r.total == 2
        assert len(r.itens) == 2

    def test_total_independe_do_limite(self, repo_em_memoria: RepositorioFavoritosEmMemoria) -> None:
        """``total`` reflete o universo filtrado, mesmo com paginação aplicada."""
        for i in range(5):
            repo_em_memoria.salvar(favorito=Favorito(titulo=f"f{i}", url=f"https://ex.com/{i}"))
        r: ResultadoListagemFavoritos = ListarFavoritos(repo=repo_em_memoria).listar(filtros=FiltrosFavorito(limite=2))
        assert len(r.itens) == 2
        assert r.total == 5


class TestObterFavorito:
    """Casos de uso ``ObterFavorito.obter``."""

    def test_retorna_favorito(self, repo_em_memoria: RepositorioFavoritosEmMemoria) -> None:
        """Id existente devolve o favorito correspondente."""
        salvo: Favorito = repo_em_memoria.salvar(favorito=Favorito(titulo="A", url="https://ex.com/a"))
        assert ObterFavorito(repo_em_memoria).obter(id_favorito=salvo.id_favorito) == salvo

    def test_retorna_none(self, repo_em_memoria: RepositorioFavoritosEmMemoria) -> None:
        """Id inexistente devolve ``None``."""
        assert ObterFavorito(repo=repo_em_memoria).obter(id_favorito=999) is None


class TestAtualizarFavorito:
    """Casos de uso ``AtualizarFavorito.atualizar``."""

    def test_atualiza_campos_parciais(self, repo_em_memoria: RepositorioFavoritosEmMemoria) -> None:
        """Só os campos informados são alterados."""
        salvo: Favorito = repo_em_memoria.salvar(favorito=Favorito(titulo="A", url="https://ex.com/a"))
        novo: Favorito = AtualizarFavorito(repo=repo_em_memoria).atualizar(id_favorito=salvo.id_favorito, titulo="B")
        assert novo.titulo == "B"
        assert novo.url == "https://ex.com/a"

    def test_nao_encontrado(self, repo_em_memoria: RepositorioFavoritosEmMemoria) -> None:
        """Id inexistente levanta ``FavoritoNaoEncontrado``."""
        with pytest.raises(expected_exception=FavoritoNaoEncontrado):
            AtualizarFavorito(repo=repo_em_memoria).atualizar(id_favorito=999, titulo="X")

    def test_colisao_url(self, repo_em_memoria: RepositorioFavoritosEmMemoria) -> None:
        """Trocar para URL de outro favorito levanta ``UrlJaExiste`` com o id conflitante."""
        a: Favorito = repo_em_memoria.salvar(favorito=Favorito(titulo="A", url="https://ex.com/a"))
        b: Favorito = repo_em_memoria.salvar(favorito=Favorito(titulo="B", url="https://ex.com/b"))
        with pytest.raises(expected_exception=UrlJaExiste) as exc:
            AtualizarFavorito(repo=repo_em_memoria).atualizar(id_favorito=b.id_favorito, url="https://ex.com/a")
        assert exc.value.conflito_com_id == a.id_favorito

    def test_mesma_url_nao_colide(self, repo_em_memoria: RepositorioFavoritosEmMemoria) -> None:
        """Manter a própria URL não é tratado como colisão."""
        salvo: Favorito = repo_em_memoria.salvar(favorito=Favorito(titulo="A", url="https://ex.com/a"))
        novo: Favorito = AtualizarFavorito(repo=repo_em_memoria).atualizar(
            id_favorito=salvo.id_favorito, url="https://ex.com/a", titulo="A2"
        )
        assert novo.titulo == "A2"

    def test_url_malformada_permitida(self, repo_em_memoria: RepositorioFavoritosEmMemoria) -> None:
        """URL não canonicalizável é aceita e resulta em ``url_canonica is None``."""
        salvo: Favorito = repo_em_memoria.salvar(favorito=Favorito(titulo="A", url="https://ex.com/a"))
        novo: Favorito = AtualizarFavorito(repo=repo_em_memoria).atualizar(
            id_favorito=salvo.id_favorito, url="javascript:void(0)"
        )
        assert novo.url == "javascript:void(0)"
        assert novo.url_canonica is None


class TestRemoverFavorito:
    """Casos de uso ``RemoverFavorito.remover``."""

    def test_remove_existente(self, repo_em_memoria: RepositorioFavoritosEmMemoria) -> None:
        """Remover id existente devolve ``True`` e esvazia o repositório."""
        salvo: Favorito = repo_em_memoria.salvar(favorito=Favorito(titulo="A", url="https://ex.com/a"))
        assert RemoverFavorito(repo=repo_em_memoria).remover(id_favorito=salvo.id_favorito)
        assert repo_em_memoria.listar(filtros=FiltrosFavorito()) == []

    def test_remove_inexistente(self, repo_em_memoria: RepositorioFavoritosEmMemoria) -> None:
        """Remover id inexistente devolve ``False``."""
        assert not RemoverFavorito(repo=repo_em_memoria).remover(id_favorito=999)


class TestExportarFavoritos:
    """Casos de uso ``ExportarFavoritos.exportar``."""

    def test_json(self, repo_em_memoria: RepositorioFavoritosEmMemoria) -> None:
        """Exporta em JSON com as chaves ``title``/``url``/``data_adicao``/``folder_path``."""
        repo_em_memoria.salvar(
            favorito=Favorito(
                titulo="A",
                url="https://ex.com/a",
                data_adicao="1700000000",
                caminho_da_pasta=("P", "S"),
            )
        )
        saida: str = ExportarFavoritos(repo=repo_em_memoria).exportar(
            filtros=FiltrosFavorito(), formato_exportacao="json"
        )
        assert json.loads(saida) == [
            {
                "title": "A",
                "url": "https://ex.com/a",
                "data_adicao": "1700000000",
                "folder_path": ["P", "S"],
            }
        ]

    def test_csv(self, repo_em_memoria: RepositorioFavoritosEmMemoria) -> None:
        """Exporta em CSV com cabeçalho fixo e pasta unida por ``/``."""
        repo_em_memoria.salvar(
            favorito=Favorito(
                titulo="A",
                url="https://ex.com/a",
                data_adicao="1700000000",
                caminho_da_pasta=("P", "S"),
            )
        )
        saida: str = ExportarFavoritos(repo=repo_em_memoria).exportar(
            filtros=FiltrosFavorito(), formato_exportacao="csv"
        )
        linhas: list[str] = saida.strip().split("\n")
        assert linhas[0] == "title,url,data_adicao,folder_path"
        assert linhas[1] == "A,https://ex.com/a,1700000000,P/S"

    @pytest.mark.parametrize("titulo", ["=SUM(A1)", "+1", "-2", "@cmd"])
    def test_csv_neutraliza_formula(
        self,
        repo_em_memoria: RepositorioFavoritosEmMemoria,
        titulo: str,
    ) -> None:
        """Títulos que começam com ``=``, ``+``, ``-`` ou ``@`` ganham prefixo ``'``."""
        repo_em_memoria.salvar(favorito=Favorito(titulo=titulo, url="https://ex.com/a"))
        saida: str = ExportarFavoritos(repo=repo_em_memoria).exportar(
            filtros=FiltrosFavorito(), formato_exportacao="csv"
        )
        assert saida.strip().split("\n")[1].startswith(f"'{titulo},")

    def test_markdown(self, repo_em_memoria: RepositorioFavoritosEmMemoria) -> None:
        """Exporta em Markdown com tabela ``Título | URL | Pasta | Data``."""
        repo_em_memoria.salvar(
            favorito=Favorito(
                titulo="A",
                url="https://ex.com/a",
                caminho_da_pasta=("P",),
            )
        )
        saida: str = ExportarFavoritos(repo=repo_em_memoria).exportar(
            filtros=FiltrosFavorito(), formato_exportacao="markdown"
        )
        assert "| A | `https://ex.com/a` | P |  |" in saida

    def test_markdown_escapa_pipe(self, repo_em_memoria: RepositorioFavoritosEmMemoria) -> None:
        r"""``|`` no título/URL/pasta é escapado com ``\\|``."""
        repo_em_memoria.salvar(favorito=Favorito(titulo="A|B", url="https://ex.com/a"))
        saida: str = ExportarFavoritos(repo=repo_em_memoria).exportar(
            filtros=FiltrosFavorito(), formato_exportacao="markdown"
        )
        assert "| A\\|B |" in saida

    @pytest.mark.parametrize(argnames="formato", argvalues=["md", "MD", ".md", "markdown", "MARKDOWN", ".markdown"])
    def test_variantes_markdown(
        self,
        repo_em_memoria: RepositorioFavoritosEmMemoria,
        formato: str,
    ) -> None:
        """``md``/``markdown`` (com ou sem ponto, qualquer caixa) caem no mesmo formato."""
        saida: str = ExportarFavoritos(repo=repo_em_memoria).exportar(
            filtros=FiltrosFavorito(), formato_exportacao=formato
        )
        assert saida.startswith("# Favoritos Exportados")

    @pytest.mark.parametrize(argnames="formato", argvalues=["json", "JSON", ".json"])
    def test_variantes_json(
        self,
        repo_em_memoria: RepositorioFavoritosEmMemoria,
        formato: str,
    ) -> None:
        """``json`` (com ou sem ponto, qualquer caixa) exporta uma lista vazia quando não há itens."""
        saida: str = ExportarFavoritos(repo=repo_em_memoria).exportar(
            filtros=FiltrosFavorito(), formato_exportacao=formato
        )
        assert json.loads(saida) == []

    def test_formato_invalido(self, repo_em_memoria: RepositorioFavoritosEmMemoria) -> None:
        """Formato fora dos suportados levanta ``FormatoExportacaoNaoSuportado``."""
        with pytest.raises(expected_exception=FormatoExportacaoNaoSuportado):
            ExportarFavoritos(repo=repo_em_memoria).exportar(filtros=FiltrosFavorito(), formato_exportacao="xml")

    def test_respeita_filtros(self, repo_em_memoria: RepositorioFavoritosEmMemoria) -> None:
        """Filtros de ``FiltrosFavorito`` são aplicados antes da serialização."""
        repo_em_memoria.salvar(favorito=Favorito(titulo="banana", url="https://ex.com/a"))
        repo_em_memoria.salvar(favorito=Favorito(titulo="maçã", url="https://ex.com/b"))
        repo_em_memoria.salvar(favorito=Favorito(titulo="cereja", url="https://ex.com/c"))
        saida: str = ExportarFavoritos(repo_em_memoria).exportar(
            filtros=FiltrosFavorito(texto="maç"),
            formato_exportacao="json",
        )
        assert len(json.loads(saida)) == 1
