# backend/app/services/bookmark_parser.py

"""Parser de favoritos exportados de navegadores."""

from dataclasses import dataclass

from bs4 import BeautifulSoup
from bs4.element import AttributeValueList, Tag


@dataclass(frozen=True)
class BookmarkImportado:
    """Favorito extraído de um arquivo HTML exportado.

    `caminho_da_pasta` é do mais externo ao mais interno: `("Tech", "Python")`
    significa bookmark dentro da pasta Python, que está dentro de Tech.
    Vazio = bookmark no nível raiz.
    """

    titulo: str
    url: str
    add_date: str
    caminho_da_pasta: tuple[str, ...]


def _caminho_de_pastas(a_tag: Tag) -> tuple[str, ...]:
    """Retorna o caminho de pastas ancestrais do link, do mais externo ao interno."""
    pastas: list[str] = []
    for dl in a_tag.find_parents("dl"):
        dt: Tag | None = dl.find_parent("dt")
        if dt is None:
            continue
        h3: Tag | None = dt.find("h3", recursive=False)
        if h3 is None:
            continue
        pastas.append(h3.get_text(strip=True))
    return tuple(reversed(pastas))


def parse_bookmarks(html_content: str) -> list[BookmarkImportado]:
    """Extrai favoritos de um HTML exportado.

    Percorre **todos** os `<a>` do documento, indistintamente, e calcula o
    caminho de pastas de cada um via ancestrais. Não duplica links de subpastas
    nem descarta links no nível raiz.

    Args:
        html_content: Conteúdo bruto do arquivo HTML.

    Returns:
        Lista de favoritos encontrados, em ordem de aparição no documento.
    """
    if not html_content:
        return []

    soup = BeautifulSoup(markup=html_content, features="html.parser")

    bookmarks: list[BookmarkImportado] = []
    for a_tag in soup.find_all("a"):
        url: str | AttributeValueList | None = a_tag.get("href")
        if not isinstance(url, str) or not url:
            continue

        add_date_raw: str | AttributeValueList | None = a_tag.get("add_date")
        add_date: str = add_date_raw if isinstance(add_date_raw, str) else ""

        bookmarks.append(
            BookmarkImportado(
                titulo=a_tag.get_text(strip=True),
                url=url,
                add_date=add_date,
                caminho_da_pasta=_caminho_de_pastas(a_tag),
            )
        )

    return bookmarks
