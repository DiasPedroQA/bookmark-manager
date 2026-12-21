# pylint: disable=line-too-long

"""Testes do domínio de favoritos."""

from __future__ import annotations

from typing import LiteralString

import pytest

from src.dominio.modelo_favoritos import (
    ORDENACOES_VALIDAS,
    Favorito,
    FiltrosFavorito,
    Icone,
    UrlCanonica,
    interpretar_favoritos_html,
    mesclar_favoritos,
)


class TestUrlCanonica:
    """Testes de URL canônica."""

    def test_lowercase_scheme_e_host(self) -> None:
        """Devolve esquema e host em minúsculas."""
        assert str(UrlCanonica.de_url_bruta(
            url="HTTPS://EX.COM/Path")) == "https://ex.com/Path"

    def test_remove_www(self) -> None:
        """Remove o subdomínio 'www'."""
        assert str(UrlCanonica.de_url_bruta(
            url="https://www.example.com/x")) == "https://example.com/x"

    def test_remove_porta_default_http(self) -> None:
        """Remove porta padrão do HTTP."""
        assert str(UrlCanonica.de_url_bruta(
            url="http://example.com:80/a")) == "http://example.com/a"

    def test_remove_porta_default_https(self) -> None:
        """Remove porta padrão do HTTPS."""
        assert str(UrlCanonica.de_url_bruta(
            url="https://example.com:443/a")) == "https://example.com/a"

    def test_mantem_porta_nao_default(self) -> None:
        """Mantém porta não padrão."""
        assert str(UrlCanonica.de_url_bruta(
            url="http://example.com:8080/a")) == "http://example.com:8080/a"

    def test_mantem_porta_80_em_https(self) -> None:
        """Mantém porta 80 em HTTPS."""
        assert str(UrlCanonica.de_url_bruta(
            url="https://example.com:80/a")) == "https://example.com:80/a"

    def test_remove_parametros_utm_case_insensitive(self) -> None:
        """Remove parâmetros UTM de forma case-insensitive."""
        url = "https://ex.com/a?utm_source=x&UTM_CAMPAIGN=y&k=1"
        assert str(UrlCanonica.de_url_bruta(url)) == "https://ex.com/a?k=1"

    def test_remove_fbclid_gclid_mc_cid_mc_eid(self) -> None:
        """Remove parâmetros de rastreamento do Facebook, Google e outros."""
        url = "https://ex.com/a?fbclid=1&gclid=2&mc_cid=3&mc_eid=4&k=9"
        assert str(UrlCanonica.de_url_bruta(url)) == "https://ex.com/a?k=9"

    def test_ordena_query_params(self) -> None:
        """Ordena parâmetros de query em ordem alfabética."""
        assert str(UrlCanonica.de_url_bruta(
            url="https://ex.com/a?b=2&a=1")) == "https://ex.com/a?a=1&b=2"

    def test_remove_barra_raiz(self) -> None:
        """Remove barra final em path raiz."""
        assert str(UrlCanonica.de_url_bruta(
            url="https://ex.com/")) == "https://ex.com"

    def test_mantem_barra_em_path_nao_raiz(self) -> None:
        """Mantém barra final em path que não seja raiz."""
        assert str(UrlCanonica.de_url_bruta(
            url="https://ex.com/a/")) == "https://ex.com/a/"

    def test_mantem_fragmento(self) -> None:
        """Mantém fragmento (hash) da URL."""
        assert str(UrlCanonica.de_url_bruta(url="https://ex.com/a#secao")) == "https://ex.com/a#secao"

    def test_devolve_none_para_urls_nao_web(self) -> None:
        """Devolve None para URLs que não sejam HTTP ou HTTPS."""
        for url in (
            "",
            "mailto:x@y",
            "javascript:void(0)",
            "https://",
            "http://",
            "//example.com/a",
            "example.com",
        ):
            assert UrlCanonica.de_url_bruta(url) is None, url


class TestFiltrosFavorito:
    """Testes de filtros de favoritos."""

    def test_defaults(self) -> None:
        """Valores padrão de filtros."""
        f = FiltrosFavorito()
        assert f.ordenacao == "data_desc"
        assert f.limite is None
        assert f.deslocamento == 0

    @pytest.mark.parametrize("ordem", sorted(ORDENACOES_VALIDAS))
    def test_aceita_todas_ordenacoes(self, ordem: str) -> None:
        """Aceita cada valor de ``ORDENACOES_VALIDAS`` sem erro."""
        FiltrosFavorito(ordenacao=ordem)

    def test_rejeita_ordenacao_desconhecida(self) -> None:
        """Ordenação fora de ``ORDENACOES_VALIDAS`` levanta ``ValueError``."""
        with pytest.raises(ValueError):
            FiltrosFavorito(ordenacao="inexistente")

    def test_rejeita_limite_negativo(self) -> None:
        """``limite`` negativo levanta ``ValueError``."""
        with pytest.raises(ValueError):
            FiltrosFavorito(limite=-1)

    def test_rejeita_deslocamento_negativo(self) -> None:
        """``deslocamento`` negativo levanta ``ValueError``."""
        with pytest.raises(ValueError):
            FiltrosFavorito(deslocamento=-1)


class TestFavorito:
    """Testes da entidade ``Favorito``."""

    def test_url_canonica_property(self) -> None:
        """``url_canonica`` deriva a URL normalizada a partir de ``url``."""
        f = Favorito(
            titulo="x",
            url="https://www.Example.com/a?utm_source=y",
        )
        assert f.url_canonica == "https://example.com/a"

    def test_url_canonica_none_quando_malformada(self) -> None:
        """``url_canonica`` é ``None`` quando a URL não é web."""
        f = Favorito(titulo="x", url="javascript:void(0)")
        assert f.url_canonica is None


class TestMesclarFavoritos:
    """Testes da regra de mesclagem ``mesclar_favoritos``."""

    def test_mantem_campos_do_existente(self) -> None:
        """``titulo``, ``url``, ``caminho_da_pasta`` e ``id_favorito`` vêm do existente."""
        existente = Favorito(
            titulo="Antigo",
            url="https://ex.com/a",
            caminho_da_pasta=("P",),
            id_favorito=1,
        )
        novo = Favorito(
            titulo="Novo",
            url="https://ex.com/b",
            caminho_da_pasta=("Q",),
            id_favorito=2,
        )
        m: Favorito = mesclar_favoritos(existente, novo)
        assert m.titulo == "Antigo"
        assert m.url == "https://ex.com/a"
        assert m.caminho_da_pasta == ("P",)
        assert m.id_favorito == 1

    def test_data_adicao_mais_antiga(self) -> None:
        """``data_adicao`` resultante é a mais antiga das duas."""
        e: Favorito = Favorito(titulo="e", url="https://ex.com/a", data_adicao="1700000000")
        n: Favorito = Favorito(titulo="n", url="https://ex.com/a", data_adicao="1600000000")
        assert mesclar_favoritos(e, n).data_adicao == "1600000000"

    def test_data_adicao_um_none(self) -> None:
        """Se só uma das pontas tem ``data_adicao``, prevalece a não nula."""
        e: Favorito = Favorito(titulo="e", url="https://ex.com/a", data_adicao="1700000000")
        n: Favorito = Favorito(titulo="n", url="https://ex.com/a")
        assert mesclar_favoritos(e, n).data_adicao == "1700000000"
        assert mesclar_favoritos(n, e).data_adicao == "1700000000"

    def test_modificado_em_mais_recente(self) -> None:
        """``modificado_em`` resultante é o mais recente das duas."""
        e: Favorito = Favorito(titulo="e", url="https://ex.com/a", modificado_em="1600000000")
        n: Favorito = Favorito(titulo="n", url="https://ex.com/a", modificado_em="1700000000")
        assert mesclar_favoritos(e, n).modificado_em == "1700000000"

    def test_etiquetas_uniao_ordenada(self) -> None:
        """``etiquetas`` resultantes são a união ordenada das duas."""
        e: Favorito = Favorito(titulo="e", url="https://ex.com/a", etiquetas=("b", "a"))
        n: Favorito = Favorito(titulo="n", url="https://ex.com/a", etiquetas=("c", "a"))
        assert mesclar_favoritos(e, n).etiquetas == ("a", "b", "c")

    def test_icone_do_existente_prevalece(self) -> None:
        """Quando ambos têm ícone, o do existente prevalece."""
        icone_e: Icone = Icone(mime="image/png", dados=b"E")
        icone_n: Icone = Icone(mime="image/png", dados=b"N")
        e: Favorito = Favorito(titulo="e", url="https://ex.com/a", icone=icone_e)
        n: Favorito = Favorito(titulo="n", url="https://ex.com/a", icone=icone_n)
        assert mesclar_favoritos(e, n).icone is icone_e

    def test_icone_herda_do_novo_quando_existente_sem(self) -> None:
        """Se o existente não tem ícone, herda o do novo."""
        icone_n: Icone = Icone(mime="image/png", dados=b"N")
        e: Favorito = Favorito(titulo="e", url="https://ex.com/a")
        n: Favorito = Favorito(titulo="n", url="https://ex.com/a", icone=icone_n)
        assert mesclar_favoritos(e, n).icone is icone_n


class TestInterpretadorHTML:
    """Testes de ``interpretar_favoritos_html`` (formato Netscape)."""

    def test_html_simples(self) -> None:
        """Um ``<A>`` na raiz vira um ``Favorito`` sem pasta."""
        html = '<DL><p><DT><A HREF="https://ex.com/a" ADD_DATE="1700000000">A</A></DL><p>'
        favs: list[Favorito] = interpretar_favoritos_html(conteudo_html=html)
        assert len(favs) == 1
        assert favs[0].titulo == "A"
        assert favs[0].url == "https://ex.com/a"
        assert favs[0].data_adicao == "1700000000"
        assert favs[0].caminho_da_pasta == ()

    def test_uma_pasta(self) -> None:
        """Um ``<H3>`` antes do ``<DL>`` do link define a pasta."""
        html = '<DL><p><DT><H3>Pasta</H3><DL><p><DT><A HREF="https://ex.com/a">A</A></DL><p></DL><p>'
        favs: list[Favorito] = interpretar_favoritos_html(conteudo_html=html)
        assert favs[0].caminho_da_pasta == ("Pasta",)

    def test_subpastas_aninhadas(self) -> None:
        """Pastas aninhadas produzem ``caminho_da_pasta`` com todos os níveis."""
        html = (
            "<DL><p>"
            "<DT><H3>P</H3>"
            "<DL><p>"
            "<DT><H3>S</H3>"
            "<DL><p>"
            '<DT><A HREF="https://ex.com/a">A</A>'
            "</DL><p>"
            "</DL><p>"
            "</DL><p>"
        )
        favs: list[Favorito] = interpretar_favoritos_html(conteudo_html=html)
        assert favs[0].caminho_da_pasta == ("P", "S")

    def test_extrai_metadados(self) -> None:
        """``ADD_DATE``, ``LAST_MODIFIED`` e ``TAGS`` são extraídos e normalizados."""
        html = (
            "<DL><p>"
            '<DT><A HREF="https://ex.com/a"'
            ' ADD_DATE="1700000000"'
            ' LAST_MODIFIED="1700000001"'
            ' TAGS="um, dois ,  tres">A</A>'
            "</DL><p>"
        )
        favs: list[Favorito] = interpretar_favoritos_html(conteudo_html=html)
        f: Favorito = favs[0]
        assert f.data_adicao == "1700000000"
        assert f.modificado_em == "1700000001"
        assert f.etiquetas == ("um", "dois", "tres")

    def test_titulo_strip_e_entidades(self) -> None:
        """Título recebe ``strip`` e entidades HTML são decodificadas."""
        html = '<DL><p><DT><A HREF="https://ex.com/a">  A &amp; B  </A></DL><p>'
        favs: list[Favorito] = interpretar_favoritos_html(conteudo_html=html)
        assert favs[0].titulo == "A & B"

    def test_ignora_link_sem_href(self) -> None:
        """``<A>`` sem atributo ``href`` é ignorado."""
        html = "<DL><p><DT><A>sem link</A></DL><p>"
        assert not interpretar_favoritos_html(conteudo_html=html)

    def test_ignora_link_href_vazio(self) -> None:
        """``<A HREF="">`` é ignorado."""
        html = '<DL><p><DT><A HREF="">vazio</A></DL><p>'
        assert not interpretar_favoritos_html(conteudo_html=html)

    def test_icone_data_uri_base64(self) -> None:
        """Testa interpretação de ícone em data URI com base64."""
        self._extracted_from_test_icone_data_uri_nao_base64_3(
            '<DL><p><DT><A HREF="https://ex.com/a" ICON="data:image/png;base64,UE5H">A</A></DL><p>',
            "image/png",
            b"PNG",
        )

    def test_icone_data_uri_nao_base64(self) -> None:
        """Testa interpretação de ícone em data URI sem base64."""
        self._extracted_from_test_icone_data_uri_nao_base64_3(
            '<DL><p><DT><A HREF="https://ex.com/a" ICON="data:image/svg+xml,<svg/>">A</A></DL><p>',
            "image/svg+xml",
            b"<svg/>",
        )

    # TODO Rename this here and in `test_icone_data_uri_base64` and `test_icone_data_uri_nao_base64`
    def _extracted_from_test_icone_data_uri_nao_base64_3(self, arg0, arg1, arg2) -> None:
        """Extrai ``Icone`` do primeiro favorito e compara mime/dados esperados."""
        html = arg0
        favs: list[Favorito] = interpretar_favoritos_html(conteudo_html=html)
        icone: Icone | None = favs[0].icone
        assert icone is not None
        assert icone.mime == arg1
        assert icone.dados == arg2

    def test_icone_invalido_vira_none(self) -> None:
        """Data URI inválido, URL http e string vazia resultam em ``icone is None``."""
        for icon in ("data:", "http://ex.com/i.png", ""):
            html: LiteralString = f'<DL><p><DT><A HREF="https://ex.com/a" ICON="{icon}">A</A></DL><p>'
            favs: list[Favorito] = interpretar_favoritos_html(conteudo_html=html)
            assert favs[0].icone is None, icon
