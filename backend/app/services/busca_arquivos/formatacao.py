"""Formatação e normalização de valores (funções puras, sem I/O).

Camada MODEL do pacote `busca_arquivos`: nada aqui lê disco, imprime ou
depende de outros módulos do projeto.
"""

from collections.abc import Iterable
from datetime import datetime, tzinfo


def formatar_numero_com_separador_de_milhar(numero: int) -> str:
    """Formata inteiro no padrão pt-BR: 1094165 → '1.094.165'."""
    return f"{numero:,}".replace(",", ".")


def formatar_tamanho_em_bytes_legivel(tamanho_bytes: int) -> str:
    """Tamanho legível: 360 → '360 B', 1094165 → '1,0 MB'.

    Levanta ValueError se tamanho_bytes for negativo.
    """
    if tamanho_bytes < 0:
        raise ValueError(f"tamanho em bytes não pode ser negativo: {tamanho_bytes}")
    unidades: tuple[str, ...] = ("B", "KB", "MB", "GB", "TB")
    valor: float = float(tamanho_bytes)
    indice_unidade: int = 0
    while valor >= 1024 and indice_unidade < len(unidades) - 1:
        valor /= 1024
        indice_unidade += 1
    if indice_unidade == 0:
        return f"{tamanho_bytes} B"
    return f"{valor:.1f}".replace(".", ",") + f" {unidades[indice_unidade]}"


def formatar_data_a_partir_de_epoch(epoch_segundos: float, *, tz: tzinfo | None = None) -> str:
    """Converte epoch para 'dd/mm/aaaa hh:mm'.

    `tz=None` usa o fuso local; passe `UTC` para resultados determinísticos.
    """
    return datetime.fromtimestamp(timestamp=epoch_segundos, tz=tz).strftime(format="%d/%m/%Y %H:%M")


def normalizar_extensoes_de_arquivo(extensoes: str | Iterable[str] | None) -> frozenset[str]:
    """'.TXT', 'md', {'.Pdf'} → frozenset({'.txt', '.md', '.pdf'}).

    Aceita str única, iterável ou None. Prefixa '.' quando ausente, força
    minúsculas e descarta valores vazios.
    """
    if extensoes is None:
        return frozenset()
    if isinstance(extensoes, str):
        extensoes = [extensoes]
    extensoes_normalizadas: set[str] = set()
    for extensao in extensoes:
        if not extensao:
            continue
        extensao_minuscula: str = extensao.lower()
        if not extensao_minuscula.startswith("."):
            extensao_minuscula = "." + extensao_minuscula
        extensoes_normalizadas.add(extensao_minuscula)
    return frozenset(extensoes_normalizadas)


def normalizar_termos_de_texto(termos: str | Iterable[str] | None) -> frozenset[str]:
    """Normaliza termos para um frozenset em minúsculas (vazios descartados).

    Aceita str única, iterável ou None. `None` vira conjunto vazio — simetria
    com `normalizar_extensoes_de_arquivo`.
    """
    if termos is None:
        return frozenset()
    if isinstance(termos, str):
        termos = [termos]
    return frozenset(termo.lower() for termo in termos if termo)
