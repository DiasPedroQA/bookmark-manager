"""Entidade e parser puro de favoritos Netscape."""

from dataclasses import dataclass
from html.parser import HTMLParser


@dataclass(frozen=True)
class Favorito:
    """Um favorito exportado por navegador."""

    titulo: str
    url: str
    data_adicao: str | None = None
    caminho_da_pasta: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        """Valida a URL essencial."""
        if not self.url:
            raise ValueError("url vazia")


class InterpretadorFavoritosHTML(HTMLParser):
    """Interpreta a estrutura Netscape `<DL>/<DT>/<H3>/<A>`."""

    def __init__(self) -> None:
        """Inicializa a estrutura de interpretação."""
        super().__init__(convert_charrefs=True)
        self.favoritos: list[Favorito] = []
        self._pastas: list[str] = []
        self._pasta_pendente: str | None = None
        self._texto_pasta: list[str] | None = None
        self._texto_link: list[str] | None = None
        self._url_pendente: str | None = None
        self._data_adicao_pendente: str | None = None
        self._dl_abriu_pasta: list[bool] = []

    def handle_starttag(
        self,
        tag: str,
        attrs: list[tuple[str, str | None]],
    ) -> None:
        """Processa uma tag de abertura HTML."""
        tag = tag.lower()
        atributos = dict(attrs)
        if tag == "a":
            self._url_pendente = atributos.get("href")
            self._data_adicao_pendente = atributos.get("add_date")
            self._texto_link = []
        elif tag == "dl":
            abriu_pasta = self._pasta_pendente is not None
            if self._pasta_pendente is not None:
                self._pastas.append(self._pasta_pendente)
                self._pasta_pendente = None
            self._dl_abriu_pasta.append(abriu_pasta)
        elif tag == "h3":
            self._texto_pasta = []

    def handle_data(self, data: str) -> None:
        """Acumula texto de pasta ou link."""
        if self._texto_pasta is not None:
            self._texto_pasta.append(data)
        if self._texto_link is not None:
            self._texto_link.append(data)

    def handle_endtag(self, tag: str) -> None:
        """Finaliza pasta ou favorito conforme a tag fechada."""
        tag = tag.lower()
        if tag == "h3" and self._texto_pasta is not None:
            self._pasta_pendente = "".join(self._texto_pasta).strip() or None
            self._texto_pasta = None
        elif tag == "a" and self._texto_link is not None:
            if self._url_pendente:
                self.favoritos.append(
                    Favorito(
                        titulo="".join(self._texto_link).strip(),
                        url=self._url_pendente,
                        data_adicao=self._data_adicao_pendente,
                        caminho_da_pasta=tuple(self._pastas),
                    )
                )
            self._url_pendente = None
            self._data_adicao_pendente = None
            self._texto_link = None

        if tag == "dl" and self._dl_abriu_pasta and self._dl_abriu_pasta.pop() and self._pastas:
            self._pastas.pop()


def interpretar_favoritos_html(conteudo_html: str) -> list[Favorito]:
    """Extrai favoritos de HTML Netscape."""
    interpretador = InterpretadorFavoritosHTML()
    interpretador.feed(conteudo_html)
    interpretador.close()
    return interpretador.favoritos
