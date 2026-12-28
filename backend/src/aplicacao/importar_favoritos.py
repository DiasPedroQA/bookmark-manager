"""Caso de uso: importar um arquivo de favoritos."""

from src.dominio.favorito import Favorito, ler_favoritos

TAMANHO_MAXIMO_EM_BYTES: int = 10 * 1024 * 1024


class ArquivoInvalido(ValueError):  # noqa: N818
    """O arquivo não pode ser importado."""


class ArquivoMuitoGrande(ValueError):  # noqa: N818
    """O arquivo passa do limite de tamanho."""


def importar_favoritos(nome: str, conteudo: bytes) -> list[Favorito]:
    """Valida o arquivo e devolve os favoritos."""
    if not nome.lower().endswith((".html", ".htm")):
        raise ArquivoInvalido("Escolha um arquivo .html ou .htm.")
    if not conteudo:
        raise ArquivoInvalido("O arquivo está vazio.")
    if len(conteudo) > TAMANHO_MAXIMO_EM_BYTES:
        raise ArquivoMuitoGrande("O arquivo passa de 10 MB.")
    try:
        texto: str = conteudo.decode("utf-8-sig")
    except UnicodeDecodeError as erro:
        raise ArquivoInvalido("O arquivo não está em UTF-8.") from erro
    return ler_favoritos(texto)
