"""Backend/src/domain/bookmarks.py.

Entidade e parser puro de favoritos.
"""

from dataclasses import dataclass
from html.parser import HTMLParser


@dataclass(frozen=True)
class Bookmark:
    """Um favorito exportado por navegador."""

    title: str
    url: str
    add_date: str | None = None
    folder_path: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        """Valida a URL essencial."""
        if not self.url:
            raise ValueError("url vazia")


class _BookmarkHTMLParser(HTMLParser):  # pylint: disable=too-many-instance-attributes
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.bookmarks: list[Bookmark] = []
        self._folders: list[str] = []
        self._pending_folder: str | None = None
        self._folder_text: list[str] | None = None
        self._link_text: list[str] | None = None
        self._pending_url: str | None = None
        self._pending_add_date: str | None = None
        self._dl_opened_folder: list[bool] = []

    def handle_starttag(
        self,
        tag: str,
        attrs: list[tuple[str, str | None]],
    ) -> None:
        tag = tag.lower()
        attributes = dict(attrs)
        if tag == "a":
            self._pending_url = attributes.get("href")
            self._pending_add_date = attributes.get("add_date")
            self._link_text = []
        elif tag == "dl":
            opened_folder = self._pending_folder is not None
            if self._pending_folder is not None:
                self._folders.append(self._pending_folder)
                self._pending_folder = None
            self._dl_opened_folder.append(opened_folder)
        elif tag == "h3":
            self._folder_text = []

    def handle_data(self, data: str) -> None:
        if self._folder_text is not None:
            self._folder_text.append(data)
        if self._link_text is not None:
            self._link_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag == "h3" and self._folder_text is not None:
            self._pending_folder = "".join(self._folder_text).strip() or None
            self._folder_text = None
        elif tag == "a" and self._link_text is not None:
            if self._pending_url:
                self.bookmarks.append(
                    Bookmark(
                        title="".join(self._link_text).strip(),
                        url=self._pending_url,
                        add_date=self._pending_add_date,
                        folder_path=tuple(self._folders),
                    )
                )
            self._pending_url = None
            self._pending_add_date = None
            self._link_text = None
        if (
            tag == "dl"
            and self._dl_opened_folder
            and self._dl_opened_folder.pop()
            and self._folders
        ):
            self._folders.pop()


def parse_bookmarks(html_content: str) -> list[Bookmark]:
    """Extrai favoritos de HTML Netscape."""
    parser = _BookmarkHTMLParser()
    parser.feed(html_content)
    parser.close()
    return parser.bookmarks
