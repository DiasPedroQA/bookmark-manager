"""Testes puros das entidades e value objects."""

from dataclasses import FrozenInstanceError
from datetime import UTC, datetime

import pytest

from src.dominio.arquivos import (
    CaminhoInvalido,
    CaminhoRelativo,
    EntradaArquivo,
    TentativaDeSairDaRaiz,
)
from src.dominio.favoritos import Favorito, interpretar_favoritos_html


@pytest.mark.parametrize(
    ("bruto", "normalizado"),
    [(".", "."), ("a", "a"), ("a/b", "a/b"), ("ação.txt", "ação.txt")],
)
def test_normalizacao_caminho(bruto: str, normalizado: str) -> None:
    """Caminhos válidos são normalizados."""
    assert CaminhoRelativo(caminho_bruto=bruto).caminho_bruto == normalizado


@pytest.mark.parametrize(
    "bruto",
    ["", "/etc/passwd", "C:/x", "a\\b", "../x", "a/../b", "a\x00b"],
)
def test_caminho_rejeita_invalido(bruto: str) -> None:
    """Caminhos perigosos são rejeitados."""
    with pytest.raises((CaminhoInvalido, TentativaDeSairDaRaiz)):
        CaminhoRelativo(caminho_bruto=bruto)


def test_caminho_e_imutavel() -> None:
    """CaminhoRelativo é congelado."""
    caminho = CaminhoRelativo(caminho_bruto="a")
    with pytest.raises(FrozenInstanceError):
        caminho.caminho_bruto = "b"  # type: ignore[misc]


def test_validacoes_entrada_arquivo() -> None:
    """Metadados inválidos são rejeitados."""
    with pytest.raises(CaminhoInvalido):
        EntradaArquivo(
            nome="",
            caminho_arquivo=CaminhoRelativo(caminho_bruto="."),
            tamanho_bytes=0,
            eh_link_simbolico=False,
            data_modificacao=datetime.now(UTC),
        )
    with pytest.raises(CaminhoInvalido):
        EntradaArquivo(
            nome="a",
            caminho_arquivo=CaminhoRelativo(caminho_bruto="a"),
            tamanho_bytes=-1,
            eh_link_simbolico=False,
            data_modificacao=datetime.now(UTC),
        )


def test_parser_favoritos_preserva_pastas() -> None:
    """Parser preserva hierarquia e links."""
    html = """
    <DL><DT><H3>Tech</H3><DL><DT><H3>Python</H3>
    <DL><DT><A HREF="https://example.com">Exemplo</A></DL>
    </DL></DL>
    """
    assert interpretar_favoritos_html(html) == [
        Favorito(
            titulo="Exemplo",
            url="https://example.com",
            caminho_da_pasta=("Tech", "Python"),
        )
    ]
