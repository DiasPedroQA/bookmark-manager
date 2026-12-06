"""Testes unitários de `formatacao`: funções puras de formatação e normalização."""

from datetime import UTC

import pytest
from backend.app.services.busca_arquivos.formatacao import (
    formatar_data_a_partir_de_epoch,
    formatar_numero_com_separador_de_milhar,
    formatar_tamanho_em_bytes_legivel,
    normalizar_extensoes_de_arquivo,
    normalizar_termos_de_texto,
)


@pytest.mark.parametrize(
    ("numero", "esperado"),
    [
        (0, "0"),
        (999, "999"),
        (1_000, "1.000"),
        (1_094_165, "1.094.165"),
        (-1_000, "-1.000"),
    ],
)
def test_numero_usa_ponto_como_separador_de_milhar(numero: int, esperado: str) -> None:
    """Formata inteiros no padrão pt-BR, inclusive negativos."""
    assert formatar_numero_com_separador_de_milhar(numero=numero) == esperado


@pytest.mark.parametrize(
    ("tamanho_bytes", "esperado"),
    [
        (0, "0 B"),
        (360, "360 B"),
        (1_023, "1023 B"),
        (1_024, "1,0 KB"),
        (1_094_165, "1,0 MB"),
        (5 * 1024**3, "5,0 GB"),
        (1024**5, "1024,0 TB"),  # TB é a maior unidade: não existe PB
    ],
)
def test_tamanho_legivel_escolhe_unidade_e_usa_virgula(tamanho_bytes: int, esperado: str) -> None:
    """Escolhe a unidade pelo múltiplo de 1024 e usa vírgula decimal."""
    assert formatar_tamanho_em_bytes_legivel(tamanho_bytes=tamanho_bytes) == esperado


def test_tamanho_legivel_rejeita_bytes_negativos() -> None:
    """Tamanho negativo é erro de uso e deve levantar ValueError."""
    with pytest.raises(ValueError, match="negativo"):
        formatar_tamanho_em_bytes_legivel(tamanho_bytes=-1)


@pytest.mark.parametrize(
    ("epoch", "esperado"),
    [(0, "01/01/1970 00:00"), (365 * 86_400, "01/01/1971 00:00")],
)
def test_data_em_utc_e_deterministica(epoch: float, esperado: str) -> None:
    """Com tz=UTC o resultado não depende do fuso da máquina."""
    assert formatar_data_a_partir_de_epoch(epoch_segundos=epoch, tz=UTC) == esperado


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [
        (None, frozenset()),
        ("", frozenset()),
        (".TXT", frozenset({".txt"})),
        ("md", frozenset({".md"})),
        ({".Pdf"}, frozenset({".pdf"})),
        (["md", "HTML", ""], frozenset({".md", ".html"})),
    ],
)
def test_extensoes_sao_normalizadas(
    entrada: str | set[str] | list[str] | None, esperado: frozenset[str]
) -> None:
    """Prefixa '.', força minúsculas, descarta vazios e aceita str, iterável ou None."""
    assert normalizar_extensoes_de_arquivo(extensoes=entrada) == esperado


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [
        ("Book", frozenset({"book"})),
        (["Book", "FAVO", ""], frozenset({"book", "favo"})),
        ([], frozenset()),
    ],
)
def test_termos_sao_normalizados_em_minusculas(
    entrada: str | list[str], esperado: frozenset[str]
) -> None:
    """Termos viram frozenset em minúsculas, sem os vazios."""
    assert normalizar_termos_de_texto(termos=entrada) == esperado
