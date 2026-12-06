"""Dataclasses de domínio do serviço de busca de arquivos."""

from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

from backend.app.services.busca_arquivos.constantes import PASTAS_IGNORADAS_PADRAO
from backend.app.services.busca_arquivos.formatacao import (
    normalizar_extensoes_de_arquivo as normalizar_extensoes,
)
from backend.app.services.busca_arquivos.formatacao import (
    normalizar_termos_de_texto as _normalizar_termos,
)

# ===========================================================================
# BUSCA
# ===========================================================================


@dataclass(frozen=True)
class ArquivoEncontrado:
    """Um arquivo que casou com os critérios de busca."""

    caminho: Path
    tamanho_bytes: int
    profundidade: int
    modificado_em_epoch: float


@dataclass(frozen=True)
class ConfiguracaoDeBusca:
    """Parâmetros imutáveis de uma busca.

    `extensoes` guarda o valor cru recebido (str ou iterável).
    `extensoes_normalizadas` é uma *view* `frozenset[str]` calculada sob demanda
    — por isso é `@property`, e não `field(init=False)` (que contaria como
    atributo de instância para o Pylint).
    """

    pasta_raiz: Path
    extensoes: str | Iterable[str]
    profundidade_maxima: int = 10
    incluir_arquivos_ocultos: bool = False
    seguir_symlinks: bool = False
    limite_resultados: int = 5_000
    pastas_ignoradas: frozenset[str] = PASTAS_IGNORADAS_PADRAO

    def __post_init__(self) -> None:
        """Valida os parâmetros."""
        if self.profundidade_maxima < 0:
            raise ValueError("profundidade_maxima não pode ser negativa")
        if self.limite_resultados <= 0:
            raise ValueError("limite_resultados deve ser positivo")
        if not normalizar_extensoes(self.extensoes):
            raise ValueError("extensoes não pode ser vazio")

    @property
    def extensoes_normalizadas(self) -> frozenset[str]:
        """Extensões em minúsculas e com ponto (view normalizada)."""
        return normalizar_extensoes(self.extensoes)


@dataclass
class ResultadoDaBusca:
    """Agregado de uma busca. `truncada=True` → bateu em limite_resultados."""

    arquivos_encontrados: list[ArquivoEncontrado] = field(default_factory=list)
    pastas_visitadas: int = 0
    arquivos_analisados: int = 0
    truncada: bool = False


# ===========================================================================
# FILTRO
# ===========================================================================


@dataclass(frozen=True)
class CriterioDeFiltro:
    """Critérios adicionais aplicados após a busca (AND lógico).

    Os três `*_normalizados` são `@property` (views calculadas sob demanda).
    Inputs ficam como `str | Iterable[str] | None` para aceitar `str`, `set`,
    `frozenset`, `list` etc. sem o consumidor precisar converter antes.
    """

    extensoes_permitidas: str | Iterable[str] | None = None
    tamanho_minimo_em_bytes: int | None = None
    tamanho_maximo_em_bytes: int | None = None
    modificado_apos_epoch: float | None = None
    nomes_que_contem: str | Iterable[str] | None = None
    caminhos_que_contem: str | Iterable[str] | None = None
    profundidade_maxima: int | None = None

    def __post_init__(self) -> None:
        """Valida faixas incoerentes."""
        if (
            self.tamanho_minimo_em_bytes is not None
            and self.tamanho_maximo_em_bytes is not None
            and self.tamanho_minimo_em_bytes > self.tamanho_maximo_em_bytes
        ):
            raise ValueError(
                "tamanho_minimo_em_bytes não pode ser maior que tamanho_maximo_em_bytes"
            )

    @property
    def extensoes_permitidas_normalizadas(self) -> frozenset[str]:
        """Extensões em minúsculas e com ponto (view normalizada)."""
        return normalizar_extensoes(self.extensoes_permitidas)

    @property
    def nomes_que_contem_normalizados(self) -> frozenset[str]:
        """Nomes em minúsculas (view normalizada)."""
        return _normalizar_termos(self.nomes_que_contem)

    @property
    def caminhos_que_contem_normalizados(self) -> frozenset[str]:
        """Caminhos em minúsculas (view normalizada)."""
        return _normalizar_termos(self.caminhos_que_contem)


@dataclass(frozen=True)
class DiagnosticoDoFiltro:
    """Veredito sobre um arquivo após aplicar um `CriterioDeFiltro`."""

    arquivo_encontrado: ArquivoEncontrado
    motivos_de_reprovacao: tuple[str, ...]

    @property
    def aprovado(self) -> bool:
        """`True` se o arquivo passou em todos os critérios do filtro."""
        return not self.motivos_de_reprovacao


# ===========================================================================
# CONTEÚDO E DESTINO
# ===========================================================================


@dataclass(frozen=True)
class ConteudoExtraido:
    """Conteúdo lido de um arquivo, já classificado e limitado."""

    origem: Path
    texto: str
    encoding_usado: str
    eh_binario: bool
    truncado: bool
    bytes_lidos: int

    def linhas(self) -> list[str]:
        """`texto` dividido em linhas (sem quebras)."""
        return self.texto.splitlines()


@dataclass(frozen=True)
class DestinoDeArquivo:
    """Onde e como gravar um arquivo novo. Sem destruição silenciosa."""

    caminho: Path
    sobrescrever: bool = False
    criar_pastas_pai: bool = True
    encoding: str = "utf-8"
