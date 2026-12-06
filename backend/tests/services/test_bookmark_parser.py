"""Testes do parser de bookmarks."""

from backend.app.services.bookmark_parser import (
    BookmarkImportado,
    parse_bookmarks,
)


def test_empty_document() -> None:
    """Documento vazio retorna lista vazia."""
    assert parse_bookmarks(html_content="") is not None


def test_single_bookmark_no_nivel_raiz() -> None:
    """Um único bookmark sem pasta ancestral."""
    html = """
    <DL><p>
      <DT><A HREF="https://openai.com" ADD_DATE="1715000000">OpenAI</A>
    </DL><p>
    """
    result: list[BookmarkImportado] = parse_bookmarks(html_content=html)

    assert len(result) == 1
    assert result[0] == BookmarkImportado(
        titulo="OpenAI",
        url="https://openai.com",
        add_date="1715000000",
        caminho_da_pasta=(),
    )


def test_bookmark_sem_titulo() -> None:
    """Link sem texto vira título vazio."""
    html = """
    <DL><p>
      <DT><A HREF="https://example.com" ADD_DATE="1715000001"></A>
    </DL><p>
    """
    result: list[BookmarkImportado] = parse_bookmarks(html_content=html)

    assert len(result) == 1
    assert result[0].titulo == ""
    assert result[0].url == "https://example.com"


def test_bookmark_sem_url_e_ignorado() -> None:
    """`<A>` sem HREF não gera bookmark."""
    html = """
    <DL><p>
      <DT><A ADD_DATE="1715000002">Invalid</A>
    </DL><p>
    """
    result: list[BookmarkImportado] = parse_bookmarks(html_content=html)

    assert result is not None


def test_bookmark_dentro_de_uma_pasta() -> None:
    """Caminho de pasta tem um elemento."""
    html = """
    <DL><p>
      <DT><H3 ADD_DATE="1714000000" LAST_MODIFIED="1716000000">Tecnologia</H3>
      <DL><p>
        <DT><A HREF="https://openai.com" ADD_DATE="1715000000">OpenAI</A>
      </DL><p>
    </DL><p>
    """
    result: list[BookmarkImportado] = parse_bookmarks(html_content=html)

    assert len(result) == 1
    assert result[0].caminho_da_pasta == ("Tecnologia",)


def test_bookmark_em_pasta_aninhada_nao_duplica() -> None:
    """Regressão do bug: link em Tech > Python aparece uma única vez, sob Python."""
    html = """
    <DL><p>
      <DT><H3>Tech</H3>
      <DL><p>
        <DT><A HREF="https://a.example">A</A>
        <DT><H3>Python</H3>
        <DL><p>
          <DT><A HREF="https://b.example">B</A>
        </DL><p>
      </DL><p>
    </DL><p>
    """
    result: list[BookmarkImportado] = parse_bookmarks(html_content=html)

    assert len(result) == 2
    por_url: dict[str, BookmarkImportado] = {bookmark.url: bookmark for bookmark in result}
    assert por_url["https://a.example"].caminho_da_pasta == ("Tech",)
    assert por_url["https://b.example"].caminho_da_pasta == ("Tech", "Python")


def test_bookmark_top_level_e_em_pasta_sao_preservados() -> None:
    """Regressão do bug: links fora de pasta não são descartados."""
    html = """
    <DL><p>
      <DT><A HREF="https://top.example">Top</A>
      <DT><H3>Pasta</H3>
      <DL><p>
        <DT><A HREF="https://inside.example">Inside</A>
      </DL><p>
    </DL><p>
    """
    result: list[BookmarkImportado] = parse_bookmarks(html_content=html)

    assert len(result) == 2
    por_url: dict[str, BookmarkImportado] = {bookmark.url: bookmark for bookmark in result}
    assert por_url["https://top.example"].caminho_da_pasta == ()
    assert por_url["https://inside.example"].caminho_da_pasta == ("Pasta",)


def test_pasta_com_tres_niveis() -> None:
    """Profundidade arbitrária de pastas é refletida no caminho."""
    html = """
    <DL><p>
      <DT><H3>A</H3>
      <DL><p>
        <DT><H3>B</H3>
        <DL><p>
          <DT><H3>C</H3>
          <DL><p>
            <DT><A HREF="https://x.example">X</A>
          </DL><p>
        </DL><p>
      </DL><p>
    </DL><p>
    """
    result: list[BookmarkImportado] = parse_bookmarks(html_content=html)

    assert len(result) == 1
    assert result[0].caminho_da_pasta == ("A", "B", "C")


def test_urls_duplicadas_nao_sao_deduplicadas() -> None:
    """Duplicatas ficam para o consumidor decidir (import futuro)."""
    html = """
    <DL><p>
      <DT><A HREF="https://google.com">Google</A>
      <DT><A HREF="https://google.com">Google Copy</A>
    </DL><p>
    """
    result: list[BookmarkImportado] = parse_bookmarks(html_content=html)

    assert len(result) == 2
    assert result[0].titulo == "Google"
    assert result[1].titulo == "Google Copy"
