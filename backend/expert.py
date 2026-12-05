"""
Busca, filtro, extração e reescrita de arquivos — tudo em uma passada.

Fluxo pensado:
    ConfiguracaoBusca  →  buscar_arquivos()  →  ResultadoBusca
                       →  filtrar_arquivos()  →  ResultadoBusca filtrado
                       →  extrair_conteudo()  →  ConteudoArquivo
                       →  criar_arquivo() / extrair_e_recriar()

Convenções:
  - `profundidade_maxima = 0` → só a raiz. `1` → raiz + filhos.
  - `extensao` aceita `".txt"`, `"txt"` ou `{".txt", ".md"}`.
  - Escrita exige `sobrescrever=True` explícito — sem destruição silenciosa.
"""
from __future__ import annotations

import os
import stat
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path

# ===========================================================================
# MODELOS DE BUSCA
# ===========================================================================


@dataclass(frozen=True)
class ConfiguracaoBusca:
    """Parâmetros imutáveis de uma busca."""
    raiz: Path
    # aceita '.html', 'html', {'.html', '.md'}
    extensao: str | Iterable[str]
    profundidade_maxima: int = 3
    incluir_ocultos: bool = False
    seguir_symlinks: bool = False          # True → risco de loop
    limite_resultados: int = 5_000
    pastas_ignoradas: frozenset[str] = frozenset(
        {"node_modules", "__pycache__", ".git", ".venv"}
    )

    def __post_init__(self) -> None:
        if self.profundidade_maxima < 0:
            raise ValueError("profundidade_maxima não pode ser negativa")
        if self.limite_resultados <= 0:
            raise ValueError("limite_resultados deve ser positivo")
        # Normaliza SEMPRE — aceita str ou iterável.
        object.__setattr__(
            self, "extensao", normalizar_extensoes(extensoes=self.extensao))


@dataclass(frozen=True)
class ArquivoEncontrado:
    """Um arquivo que casou com os critérios de busca."""
    caminho: Path
    tamanho_bytes: int
    profundidade: int
    modificado_em: float                   # epoch seconds


@dataclass
class ResultadoBusca:
    """Agregado de uma busca. `truncada=True` → bateu em limite_resultados."""
    arquivos: list[ArquivoEncontrado] = field(default_factory=list)
    pastas_visitadas: int = 0
    truncada: bool = False


# ===========================================================================
# MODELOS DE FILTRO
# ===========================================================================

@dataclass(frozen=True)
class CriterioFiltro:
    """Critérios adicionais aplicados após a busca.

    Todos opcionais. O arquivo é mantido somente se TODOS os critérios
    preenchidos forem satisfeitos (AND lógico).
    """
    extensao_em: frozenset[str] | None = None
    tamanho_minimo: int | None = None
    tamanho_maximo: int | None = None
    modificado_apos: float | None = None       # epoch seconds
    nome_contem: str | None = None             # case-insensitive
    caminho_contem: str | None = None          # case-insensitive
    profundidade_maxima: int | None = None

    def __post_init__(self) -> None:
        if self.extensao_em is not None:
            object.__setattr__(self, "extensao_em",
                               normalizar_extensoes(extensoes=self.extensao_em))
        if self.nome_contem is not None:
            object.__setattr__(self, "nome_contem", self.nome_contem.lower())
        if self.caminho_contem is not None:
            object.__setattr__(self, "caminho_contem",
                               self.caminho_contem.lower())


# ===========================================================================
# MODELOS DE CONTEÚDO E DESTINO
# ===========================================================================

@dataclass(frozen=True)
class ConteudoArquivo:
    """Conteúdo lido de um arquivo, já classificado e limitado.

    `eh_binario=True` → `texto` fica vazio de propósito (não tentamos
    decodificar binário). `truncado=True` → `max_bytes` foi atingido.
    """
    origem: Path
    texto: str
    encoding_usado: str
    eh_binario: bool
    truncado: bool
    bytes_lidos: int

    def linhas(self) -> list[str]:
        """Conveniência: `texto` dividido em linhas."""
        return self.texto.splitlines()


@dataclass(frozen=True)
class DestinoArquivo:
    """Onde e como gravar um arquivo novo.

    Segurança: `sobrescrever=False` por padrão. Nada é destruído sem opt-in.
    """
    caminho: Path
    sobrescrever: bool = False
    criar_pastas_pai: bool = True
    encoding: str = "utf-8"

# ===========================================================================
# HELPERS DE BUSCA (uma responsabilidade por função)
# ===========================================================================


def normalizar_extensoes(extensoes: str | Iterable[str] | None) -> frozenset[str]:
    """'.TXT', 'md', {'.Pdf'} → {'.txt', '.md', '.pdf'}. Aceita str única."""
    if extensoes is None:
        return frozenset()
    if isinstance(extensoes, str):
        extensoes = [extensoes]
    out: set[str] = set()
    for ext in extensoes:
        if not ext:
            continue
        ext: str = ext.lower()
        if not ext.startswith("."):
            ext = "." + ext
        out.add(ext)
    return frozenset(out)


def _eh_oculto(caminho: str) -> bool:
    """Oculto = prefixo '.' (Unix/macOS) ou FILE_ATTRIBUTE_HIDDEN (Windows)."""
    if os.path.basename(caminho).startswith("."):
        return True
    if os.name == "nt":
        try:
            attrs = os.stat(caminho).st_file_attributes
        except OSError:
            return False
        return bool(attrs & stat.FILE_ATTRIBUTE_HIDDEN)
    return False


def _profundidade_relativa(dirpath: str, raiz: str) -> int:
    rel = os.path.relpath(dirpath, raiz)
    return 0 if rel == "." else rel.count(os.sep) + 1


def _deve_entrar_na_pasta(caminho: str, nome: str, configuracao: ConfiguracaoBusca) -> bool:
    if not configuracao.incluir_ocultos and _eh_oculto(caminho):
        return False
    return nome not in configuracao.pastas_ignoradas


def _podar_subpastas(dirpath: str, dirnames: list[str],
                     configuracao: ConfiguracaoBusca, profundidade: int) -> None:
    """Podagem in-place. Se no limite, esvazia (não desce mais)."""
    if profundidade >= configuracao.profundidade_maxima:
        dirnames[:] = []
        return
    dirnames[:] = [
        n for n in dirnames
        if _deve_entrar_na_pasta(os.path.join(dirpath, n), n, configuracao=configuracao)
    ]


def _arquivo_se_casa(dirpath: str, nome: str, configuracao: ConfiguracaoBusca,
                     profundidade: int) -> ArquivoEncontrado | None:
    ext: str = os.path.splitext(nome)[1].lower()
    if ext not in configuracao.extensao:
        return None
    caminho: str = os.path.join(dirpath, nome)
    if not configuracao.incluir_ocultos and _eh_oculto(caminho):
        return None
    try:
        info = os.stat(caminho)
    except OSError:
        return None
    return ArquivoEncontrado(
        caminho=Path(caminho),
        tamanho_bytes=info.st_size,
        profundidade=profundidade,
        modificado_em=info.st_mtime,
    )

# ===========================================================================
# BUSCA
# ===========================================================================


def buscar_arquivos(configuracao: ConfiguracaoBusca) -> ResultadoBusca:
    """Uma passada de os.walk com podagem. Retorna `ResultadoBusca`."""
    raiz: str = os.path.normpath(os.fspath(configuracao.raiz))
    if not os.path.isdir(raiz):
        raise ValueError(f"Raiz não é uma pasta: {raiz}")

    resultado = ResultadoBusca()

    for dirpath, dirnames, filenames in os.walk(
        raiz, topdown=True, followlinks=configuracao.seguir_symlinks
    ):
        profundidade: int = _profundidade_relativa(dirpath, raiz)
        _podar_subpastas(dirpath, dirnames, configuracao, profundidade)
        resultado.pastas_visitadas += 1

        for nome in filenames:
            achado: ArquivoEncontrado | None = _arquivo_se_casa(
                dirpath, nome, configuracao, profundidade)
            if achado is None:
                continue
            resultado.arquivos.append(achado)
            if len(resultado.arquivos) >= configuracao.limite_resultados:
                resultado.truncada = True
                return resultado

    return resultado

# ===========================================================================
# FILTRO PÓS-BUSCA
# ===========================================================================


def _arquivo_casa_criterio(arquivo: ArquivoEncontrado, filtro: CriterioFiltro) -> bool:
    """Retorna True se TODOS os critérios preenchidos casarem (AND)."""
    if filtro.extensao_em is not None and arquivo.caminho.suffix.lower() not in filtro.extensao_em:
        return False
    if filtro.tamanho_minimo is not None and arquivo.tamanho_bytes < filtro.tamanho_minimo:
        return False
    if filtro.tamanho_maximo is not None and arquivo.tamanho_bytes > filtro.tamanho_maximo:
        return False
    if filtro.modificado_apos is not None and arquivo.modificado_em < filtro.modificado_apos:
        return False
    if filtro.nome_contem is not None and filtro.nome_contem not in arquivo.caminho.name.lower():
        return False
    if filtro.caminho_contem is not None and filtro.caminho_contem not in str(arquivo.caminho).lower():
        return False
    return not (filtro.profundidade_maxima is not None and arquivo.profundidade > filtro.profundidade_maxima)


def filtrar_arquivos(resultado: ResultadoBusca, filtro: CriterioFiltro) -> ResultadoBusca:
    """Retorna novo `ResultadoBusca` só com os arquivos que casam o critério.

    `truncada` é preservado do resultado original (reflete a busca, não o filtro).
    """
    filtros: list[ArquivoEncontrado] = [
        a for a in resultado.arquivos if _arquivo_casa_criterio(a, filtro)]
    return ResultadoBusca(
        arquivos=filtros,
        pastas_visitadas=resultado.pastas_visitadas,
        truncada=resultado.truncada,
    )

# ===========================================================================
# EXTRAÇÃO DE CONTEÚDO
# ===========================================================================

_TAMANHO_AMOSTRA_BINARIA = 8192


def extrair_conteudo(
    caminho: Path,
    *,
    max_bytes: int = 5 * 1024 * 1024,
    encoding_preferido: str = "utf-8",
) -> ConteudoArquivo:
    """Lê um arquivo regular respeitando `max_bytes`.

    - Detecta binário pela presença de NUL nos primeiros bytes.
    - Tenta `encoding_preferido`; cai para `latin-1` (nunca falha).
    - Trunca em `max_bytes`, marcando `truncado=True`.
    """
    if max_bytes <= 0:
        raise ValueError("max_bytes deve ser positivo")
    if not caminho.is_file():
        raise ValueError(f"Não é um arquivo regular: {caminho}")

    tamanho: int = caminho.stat().st_size
    truncado: bool = tamanho > max_bytes
    limite: int = min(tamanho, max_bytes)

    with open(caminho, "rb") as f:
        dados: bytes = f.read(limite)

    eh_binario: bool = b"\x00" in dados[:_TAMANHO_AMOSTRA_BINARIA]
    if eh_binario:
        return ConteudoArquivo(
            origem=caminho, texto="", encoding_usado="",
            eh_binario=True, truncado=truncado, bytes_lidos=len(dados),
        )

    try:
        texto: str = dados.decode(encoding=encoding_preferido)
        encoding_usado: str = encoding_preferido
    except UnicodeDecodeError:
        texto: str = dados.decode("latin-1")
        encoding_usado: str = "latin-1"

    return ConteudoArquivo(
        origem=caminho, texto=texto, encoding_usado=encoding_usado,
        eh_binario=False, truncado=truncado, bytes_lidos=len(dados),
    )

# ===========================================================================
# ESCRITA
# ===========================================================================

def criar_arquivo(destino: DestinoArquivo, conteudo: str) -> Path:
    """Escreve `conteudo` em `destino.caminho`. Retorna o caminho final.

    Regras de segurança:
      - Recusa sobrescrever se `sobrescrever=False` e o arquivo existe.
      - Cria pastas-pai se `criar_pastas_pai=True`.
    """
    if not destino.sobrescrever and destino.caminho.exists():
        raise FileExistsError(
            f"Já existe: {destino.caminho} "
            f"(use sobrescrever=True se for intencional)"
        )
    if destino.criar_pastas_pai:
        destino.caminho.parent.mkdir(parents=True, exist_ok=True)
    destino.caminho.write_text(data=conteudo, encoding=destino.encoding)
    return destino.caminho

# ===========================================================================
# PIPELINE: EXTRAIR → TRANSFORMAR → RECRIAR
# ===========================================================================


def extrair_e_recriar(
    origem: Path,
    destino: DestinoArquivo,
    *,
    transformacao: Callable[[str], str] | None = None,
    max_bytes: int = 5 * 1024 * 1024,
) -> Path:
    """Lê `origem`, aplica `transformacao` (opcional), grava em `destino`.

    Levanta `ValueError` se `origem` for binário — não processamos binário
    silenciosamente.
    """
    conteudo: ConteudoArquivo = extrair_conteudo(
        caminho=origem, max_bytes=max_bytes)
    if conteudo.eh_binario:
        raise ValueError(f"Arquivo binário, não será processado: {origem}")
    texto_saida: str = transformacao(
        conteudo.texto) if transformacao else conteudo.texto
    return criar_arquivo(destino, conteudo=texto_saida)


def processar_resultado(
    resultado: ResultadoBusca,
    pasta_destino: Path,
    *,
    transformacao: Callable[[str], str] | None = None,
    max_bytes: int = 5 * 1024 * 1024,
) -> list[Path]:
    """Para cada arquivo do resultado, extrai, transforma e grava em `pasta_destino`.

    Falhas por arquivo (binário, sem permissão) são registradas e a iteração
    continua — o retorno traz só os arquivos efetivamente criados.
    """
    arquivos_criados: list[Path] = []
    for arquivo in resultado.arquivos:
        destino = DestinoArquivo(caminho=pasta_destino / arquivo.caminho.name)
        try:
            arquivos_criados.append(
                extrair_e_recriar(
                    origem=arquivo.caminho, destino=destino,
                    transformacao=transformacao, max_bytes=max_bytes,
                )
            )
        except (OSError, ValueError) as exc:
            print(f"[ignorado] {arquivo.caminho}: {exc}")
    return arquivos_criados


# ===========================================================================
# EXEMPLO
# ===========================================================================

if __name__ == "__main__":
    config = ConfiguracaoBusca(
        raiz=Path.home() / "Downloads",
        extensao=".html",
        profundidade_maxima=2,
        limite_resultados=100,
    )
    achados: ResultadoBusca = buscar_arquivos(configuracao=config)

    # Filtro pós-busca: só .html com "deepseek" no nome, abaixo de 1 MB.
    criterio = CriterioFiltro(
        nome_contem="deepseek",
        tamanho_maximo=1_000_000,
    )
    filtrados: ResultadoBusca = filtrar_arquivos(
        resultado=achados, filtro=criterio)

    print(
        f"Buscados: {len(achados.arquivos)} | Filtrados: {len(filtrados.arquivos)}")

    # Exemplo: extrair e recriar cada um em `~/tmp/saida/`, sem transformar.
    pasta_saida: Path = Path.home() / "tmp" / "saida"
    criados: list[Path] = processar_resultado(
        resultado=filtrados, pasta_destino=pasta_saida)
    print(f"Criados: {len(criados)}")
    for c in criados:
        print(c)
