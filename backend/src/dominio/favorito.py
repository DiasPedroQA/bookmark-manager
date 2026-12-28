"""Favorito e leitura do HTML exportado pelo navegador."""

from dataclasses import dataclass
from html.parser import HTMLParser


@dataclass(frozen=True)
class Favorito:
    """Um link salvo e a pasta onde ele estava."""

    titulo: str
    url: str
    pasta: tuple[str, ...] = ()
    data_adicao: str = ""


class _LeitorDeFavoritos(HTMLParser):
    """Acompanha as pastas abertas enquanto lê os links."""

    def __init__(self) -> None:
        """Começa sem pastas nem favoritos."""
        super().__init__()
        self.favoritos: list[Favorito] = []
        self._niveis: list[str | None] = []
        self._proxima_pasta: str | None = None
        self._url: str = ""
        self._data_adicao: str = ""
        self._texto: str = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Abre um nível de pasta ou começa a ler um nome."""
        if tag == "dl":
            self._niveis.append(self._proxima_pasta)
            self._proxima_pasta = None
        elif tag in ("h3", "a"):
            self._texto = ""
        if tag == "a":
            atributos: dict[str, str | None] = dict(attrs)
            self._url = atributos.get("href") or ""
            self._data_adicao = atributos.get("add_date") or ""

    def handle_data(self, data: str) -> None:
        """Acumula o texto da tag atual."""
        self._texto += data

    def handle_endtag(self, tag: str) -> None:
        """Guarda o nome da pasta, registra o link ou fecha o nível."""
        if tag == "h3":
            self._proxima_pasta = self._texto.strip()
        elif tag == "a" and self._url:
            pasta: tuple[str, ...] = tuple(nome for nome in self._niveis if nome)
            titulo: str = self._texto.strip() or self._url
            self.favoritos.append(Favorito(titulo, self._url, pasta, self._data_adicao))
            self._url = ""
        elif tag == "dl" and self._niveis:
            self._niveis.pop()


def ler_favoritos(conteudo_html: str) -> list[Favorito]:
    """Extrai os favoritos do HTML."""
    leitor = _LeitorDeFavoritos()
    leitor.feed(conteudo_html)
    leitor.close()
    return leitor.favoritos
