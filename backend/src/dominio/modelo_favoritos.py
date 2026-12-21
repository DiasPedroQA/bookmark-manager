"""Entidade, value objects, parser e porta de repositório de favoritos."""

from __future__ import annotations

import base64
from abc import ABC, abstractmethod
from dataclasses import dataclass, replace
from html.parser import HTMLParser
from urllib.parse import SplitResult, parse_qsl, unquote_to_bytes, urlencode, urlsplit, urlunsplit


# --------------------------------------------------------------------------- #
# Value objects
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class Icone:
    """Ícone de um favorito (mime + bytes decodificados do data URI)."""

    mime: str
    dados: bytes


_PARAMETROS_RASTREAMENTO_EXATOS: frozenset[str] = frozenset({"fbclid", "gclid", "mc_cid", "mc_eid"})


def _eh_parametro_rastreamento(nome: str) -> bool:
    """Indica se ``nome`` é um parâmetro de rastreamento a remover."""
    n = nome.lower()
    return n.startswith("utm_") or n in _PARAMETROS_RASTREAMENTO_EXATOS


def _canonicalizar_url(url: str) -> str | None:
    """Aplica as regras de canonicalização; devolve ``None`` se não for URL web."""
    try:
        partes: SplitResult = urlsplit(url.strip())
    except ValueError:
        return None
    if not partes.netloc:
        return None
    scheme: str = partes.scheme.lower()
    if scheme not in ("http", "https"):
        return None
    host: str = (partes.hostname or "").lower()
    if not host:
        return None
    if host.startswith("www."):
        host = host[4:]
    porta: int | None = partes.port
    if (scheme == "http" and porta in (None, 80)) or (scheme == "https" and porta in (None, 443)):
        netloc: str = host
    else:
        netloc = f"{host}:{porta}"
    path: str = partes.path or ""
    if path == "/":
        path = ""
    query_pares: list[tuple[str, str]] = [
        (k, v)
        for (k, v) in parse_qsl(partes.query, keep_blank_values=True)
        if not _eh_parametro_rastreamento(k)
    ]
    query_pares.sort(key=lambda par: (par[0], par[1]))
    query: str = urlencode(query_pares, doseq=True)
    return urlunsplit((scheme, netloc, path, query, partes.fragment))


@dataclass(frozen=True)
class UrlCanonica:
    """URL normalizada para deduplicação (nunca exibida ao usuário)."""

    valor: str

    @classmethod
    def de_url_bruta(cls, url: str) -> UrlCanonica | None:
        """Tenta canonicalizar; ``None`` se a URL não for parseável como web."""
        canonica: str | None = _canonicalizar_url(url)
        return None if canonica is None else cls(valor=canonica)

    def __str__(self) -> str:
        """Retorna a URL canônica como string."""
        return self.valor


ORDENACOES_VALIDAS: frozenset[str] = frozenset(
    {
        "data_desc",
        "data_asc",
        "titulo_asc",
        "titulo_desc",
        "url_asc",
        "url_desc",
        "pasta_asc",
        "pasta_desc",
    }
)


@dataclass(frozen=True)
class FiltrosFavorito:
    """Filtros de listagem/busca."""

    texto: str | None = None
    tag: str | None = None
    pasta: str | None = None
    ordenacao: str = "data_desc"
    limite: int | None = None
    deslocamento: int = 0

    def __post_init__(self) -> None:
        """Valida ordenação e limites não negativos."""
        if self.ordenacao not in ORDENACOES_VALIDAS:
            raise ValueError(f"Ordenação inválida: {self.ordenacao}")
        if self.limite is not None and self.limite < 0:
            raise ValueError("limite deve ser >= 0")
        if self.deslocamento < 0:
            raise ValueError("deslocamento deve ser >= 0")


# --------------------------------------------------------------------------- #
# Entidade
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class Favorito:
    """Favorito persistível."""

    titulo: str
    url: str
    data_adicao: str | None = None
    caminho_da_pasta: tuple[str, ...] = ()
    modificado_em: str | None = None
    etiquetas: tuple[str, ...] = ()
    icone: Icone | None = None
    id_favorito: int = None

    @property
    def url_canonica(self) -> str | None:
        """URL canônica derivada de ``url``; ``None`` se malformada."""
        canonica: UrlCanonica | None = UrlCanonica.de_url_bruta(url=self.url)
        return canonica.valor if canonica is not None else None


# --------------------------------------------------------------------------- #
# Mesclagem (usada na deduplicação automática)
# --------------------------------------------------------------------------- #
def _comparar_timestamps(a: str, b: str) -> int:
    """Compara dois timestamps (numéricos ou textuais): -1, 0 ou 1."""
    try:
        ia, ib = int(a), int(b)
        return (ia > ib) - (ia < ib)
    except ValueError:
        return (a > b) - (a < b)


def _mais_antiga(a: str | None, b: str | None) -> str | None:
    """Devolve o mais antigo entre dois timestamps (ou o não nulo)."""
    if a is None:
        return b
    if b is None:
        return a
    return a if _comparar_timestamps(a, b) <= 0 else b


def _mais_recente(a: str | None, b: str | None) -> str | None:
    """Devolve o mais recente entre dois timestamps (ou o não nulo)."""
    if a is None:
        return b
    if b is None:
        return a
    return a if _comparar_timestamps(a, b) >= 0 else b


def mesclar_favoritos(existente: Favorito, novo: Favorito) -> Favorito:
    """Mescla ``novo`` sobre ``existente`` segundo a regra de deduplicação.

    * ``titulo``, ``url``, ``caminho_da_pasta`` → mantém o existente
    * ``data_adicao`` → a mais antiga das duas
    * ``modificado_em`` → a mais recente das duas
    * ``etiquetas`` → união ordenada
    * ``icone`` → mantém o existente; herda o do novo se o existente não tiver
    * ``id_favorito`` → mantém o do existente
    """
    etiquetas: tuple[str, ...] = tuple(sorted(set(existente.etiquetas) | set(novo.etiquetas)))
    return replace(
        existente,
        data_adicao=_mais_antiga(existente.data_adicao, novo.data_adicao),
        modificado_em=_mais_recente(existente.modificado_em, novo.modificado_em),
        etiquetas=etiquetas,
        icone=existente.icone if existente.icone is not None else novo.icone,
    )


# --------------------------------------------------------------------------- #
# Porta de repositório
# --------------------------------------------------------------------------- #
class PortaRepositorioFavoritos(ABC):
    """Porta mínima de persistência de favoritos."""

    @abstractmethod
    def salvar(self, favorito: Favorito) -> Favorito:
        """Persiste um novo favorito e devolve a instância com id preenchido."""

    @abstractmethod
    def obter(self, id_favorito: int) -> Favorito | None:
        """Retorna o favorito com o id informado, ou ``None``."""

    @abstractmethod
    def obter_por_url_canonica(
        self,
        url_canonica: str,
        *,
        ignorar_id: int | None = None,
    ) -> Favorito | None:
        """Busca favorito pela URL canônica, opcionalmente ignorando um id."""

    @abstractmethod
    def listar(self, filtros: FiltrosFavorito) -> list[Favorito]:
        """Lista favoritos aplicando filtros e ordenação."""

    @abstractmethod
    def contar(self, filtros: FiltrosFavorito) -> int:
        """Conta favoritos que satisfazem os filtros."""

    @abstractmethod
    def atualizar(self, favorito: Favorito) -> Favorito | None:
        """Atualiza um favorito existente; ``None`` se o id não existir."""

    @abstractmethod
    def remover(self, id_favorito: int) -> bool:
        """Remove o favorito; ``True`` se algo foi removido."""


# --------------------------------------------------------------------------- #
# Parser Netscape
# --------------------------------------------------------------------------- #
def _parsear_data_uri(valor: str | None) -> Icone | None:
    """Decodifica um ``data:`` URI em ``Icone``; ``None`` se inválido."""
    if not valor or not valor.startswith("data:"):
        return None
    try:
        cabecalho, payload = valor.split(",", 1)
    except ValueError:
        return None
    mime = cabecalho[5:].split(";")[0].strip().lower() or "application/octet-stream"
    if ";base64" in cabecalho:
        try:
            dados: bytes = base64.b64decode(payload)
        except ValueError:
            return None
    else:
        dados = unquote_to_bytes(payload)
    return Icone(mime=mime, dados=dados)


class InterpretadorFavoritosHTML(HTMLParser):
    """Interpreta a estrutura Netscape ``<DL>/<DT>/<H3>/<A>``."""

    def __init__(self) -> None:
        """Inicializa o estado interno do parser."""
        super().__init__(convert_charrefs=True)
        self.favoritos: list[Favorito] = []
        self._pastas: list[str] = []
        self._pasta_pendente: str | None = None
        self._texto_pasta: list[str] | None = None
        self._texto_link: list[str] | None = None
        self._atributos_link: dict[str, str | None] | None = None
        self._dl_abriu_pasta: list[bool] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Processa uma tag de abertura HTML."""
        tag = tag.lower()
        atributos: dict[str, str | None] = dict(attrs)
        if tag == "a":
            self._atributos_link = atributos
            self._texto_link = []
        elif tag == "dl":
            abriu_pasta: bool = self._pasta_pendente is not None
            if self._pasta_pendente is not None:
                self._pastas.append(self._pasta_pendente)
                self._pasta_pendente = None
            self._dl_abriu_pasta.append(abriu_pasta)
        elif tag == "h3":
            self._texto_pasta = []

    def handle_data(self, data: str) -> None:
        """Acumula texto de pasta ou de link."""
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
        elif tag == "a" and self._texto_link is not None and self._atributos_link is not None:
            if url := self._atributos_link.get("href"):
                etiquetas_brutas: str = self._atributos_link.get("tags") or ""
                etiquetas: tuple[str, ...] = tuple(
                    t.strip() for t in etiquetas_brutas.split(",") if t.strip()
                )
                self.favoritos.append(
                    Favorito(
                        titulo="".join(self._texto_link).strip(),
                        url=url,
                        data_adicao=self._atributos_link.get("add_date"),
                        modificado_em=self._atributos_link.get("last_modified"),
                        caminho_da_pasta=tuple(self._pastas),
                        etiquetas=etiquetas,
                        icone=_parsear_data_uri(self._atributos_link.get("icon")),
                    )
                )
            self._texto_link = None
            self._atributos_link = None
        if tag == "dl" and self._dl_abriu_pasta and self._dl_abriu_pasta.pop() and self._pastas:
            self._pastas.pop()


def interpretar_favoritos_html(conteudo_html: str) -> list[Favorito]:
    """Extrai favoritos de HTML Netscape."""
    interpretador = InterpretadorFavoritosHTML()
    interpretador.feed(conteudo_html)
    interpretador.close()
    return interpretador.favoritos
