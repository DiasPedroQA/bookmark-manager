# backend/app/services/bookmark_parser.py

"""Parser de favoritos exportados de navegadores."""

from bs4 import BeautifulSoup
from bs4._typing import _AtMostOneTag
from bs4.element import AttributeValueList


def parse_bookmarks(html_content: str) -> list[dict[str, str | AttributeValueList | None]]:
    """
    Extrai favoritos de um HTML exportado.

    Args:
        html_content:
            Conteúdo bruto do arquivo HTML.

    Returns:
        Lista de favoritos encontrados.
    """
    if not html_content:
        return []

    soup = BeautifulSoup(
        markup=html_content,
        features="html.parser"
    )

    bookmarks: list[dict[str, str | AttributeValueList | None]] = []

    current_folder: str = ""

    for h3 in soup.find_all(name="h3"):

        current_folder = h3.get_text(strip=True)

        dl: _AtMostOneTag | None = h3.find_next(name="dl")

        if not dl:
            continue

        for a in dl.find_all(name="a"):

            url: str | AttributeValueList | None = a.get("href")

            if not url:
                continue

            bookmarks.append({
                "title": a.get_text(strip=True),
                "url": url,
                "add_date": a.get("add_date", ""),
                "folder": current_folder
            })

    if bookmarks:
        return bookmarks

    for a in soup.find_all(name="a"):

        url: str | AttributeValueList | None = a.get("href")

        if not url:
            continue

        bookmarks.append({
            "title": a.get_text(strip=True),
            "url": url,
            "add_date": a.get("add_date", ""),
            "folder": ""
        })

    return bookmarks
