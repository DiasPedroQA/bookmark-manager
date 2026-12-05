"""Arquivo de teste para o parser de bookmarks."""

from bs4.element import AttributeValueList

from backend.app.services.bookmark_parser import parse_bookmarks


def test_empty_document() -> None:
    """Testa o parser com um documento HTML vazio."""
    result: list[dict[str, str | AttributeValueList | None]] = parse_bookmarks(
        html_content="")

    assert result == []


def test_single_bookmark() -> None:
    """Testa o parser com um único bookmark."""
    html = """
    <DT>
      <A HREF="https://openai.com"
         ADD_DATE="1715000000">
         OpenAI
      </A>
    </DT>
    """

    result: list[dict[str, str | AttributeValueList | None]
                 ] = parse_bookmarks(html_content=html)

    assert len(result) == 1

    assert result[0]["title"] == "OpenAI"
    assert result[0]["url"] == "https://openai.com"
    assert result[0]["add_date"] == "1715000000"


def test_bookmark_without_title() -> None:
    """Testa o parser com um bookmark sem título."""
    html = """
    <DT>
      <A HREF="https://example.com"
         ADD_DATE="1715000001">
      </A>
    </DT>
    """

    result: list[dict[str, str | AttributeValueList | None]
                 ] = parse_bookmarks(html_content=html)

    assert len(result) == 1

    assert result[0]["title"] == ""
    assert result[0]["url"] == "https://example.com"


def test_bookmark_without_url_is_ignored() -> None:
    """Testa o parser com um bookmark sem URL, que deve ser ignorado."""
    html = """
    <DT>
      <A ADD_DATE="1715000002">
        Invalid
      </A>
    </DT>
    """

    result: list[dict[str, str | AttributeValueList | None]
                 ] = parse_bookmarks(html_content=html)

    assert len(result) == 0


def test_folder_information() -> None:
    """Testa o parser com informações de pasta."""
    html = """
    <DT>
      <H3
        ADD_DATE="1714000000"
        LAST_MODIFIED="1716000000">
        Tecnologia
      </H3>

      <DL>

        <DT>
          <A
            HREF="https://openai.com"
            ADD_DATE="1715000000">
            OpenAI
          </A>
        </DT>

      </DL>
    </DT>
    """

    result: list[dict[str, str | AttributeValueList | None]
                 ] = parse_bookmarks(html_content=html)

    assert len(result) == 1

    assert result[0]["folder"] == "Tecnologia"


def test_duplicate_urls_are_returned_for_later_processing() -> None:
    """Testa o parser com URLs duplicadas.

    As URLs duplicadas devem ser retornadas para processamento posterior.
    """
    html = """
    <DT>
      <A HREF="https://google.com">
      Google
      </A>
    </DT>

    <DT>
      <A HREF="https://google.com">
      Google Copy
      </A>
    </DT>
    """

    result: list[dict[str, str | AttributeValueList | None]
                 ] = parse_bookmarks(html_content=html)

    assert len(result) == 2
