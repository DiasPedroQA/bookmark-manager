"""Testes do domínio de sistema de arquivos."""

from __future__ import annotations

import inspect
from datetime import UTC, datetime

import pytest

from src.dominio.sistema_arquivos import (
    CaminhoInvalido,
    CaminhoRelativo,
    Diretorio,
    EntradaArquivo,
    PortaSistemaArquivos,
    TentativaDeSairDaRaiz,
)


class TestCaminhoRelativoNormalizacao:
    """Normalização de ``CaminhoRelativo``."""

    def test_normaliza_segmentos_vazios_e_ponto(self) -> None:
        """Segmentos vazios e ``.`` são removidos do caminho."""
        c = CaminhoRelativo(caminho_bruto="a//b/./c")
        assert c.caminho_bruto == "a/b/c"

    def test_ponto_vira_raiz(self) -> None:
        """``.`` e variantes normalizam para ``.``."""
        assert CaminhoRelativo(caminho_bruto=".").caminho_bruto == "."
        assert CaminhoRelativo(caminho_bruto="././").caminho_bruto == "."

    def test_str_devolve_bruto_normalizado(self) -> None:
        """``__str__`` devolve o ``caminho_bruto`` sem barra final."""
        c = CaminhoRelativo(caminho_bruto="a/b/")
        assert str(c) == "a/b"


class TestCaminhoRelativoValidacao:
    """Regras de rejeição de caminhos malformados."""

    def test_rejeita_vazio(self) -> None:
        """String vazia levanta ``CaminhoInvalido``."""
        with pytest.raises(expected_exception=CaminhoInvalido):
            CaminhoRelativo(caminho_bruto="")

    def test_rejeita_byte_nulo(self) -> None:
        """Byte nulo no caminho levanta ``CaminhoInvalido``."""
        with pytest.raises(expected_exception=CaminhoInvalido):
            CaminhoRelativo(caminho_bruto="a\x00b")

    def test_rejeita_backslash(self) -> None:
        """Backslash levanta ``CaminhoInvalido`` (só ``/`` é aceito)."""
        with pytest.raises(expected_exception=CaminhoInvalido):
            CaminhoRelativo(caminho_bruto="a\\b")

    def test_rejeita_caminho_absoluto_unix(self) -> None:
        """Caminho começando com ``/`` levanta ``CaminhoInvalido``."""
        with pytest.raises(expected_exception=CaminhoInvalido):
            CaminhoRelativo(caminho_bruto="/etc/passwd")

    def test_rejeita_caminho_windows(self) -> None:
        """Caminho com drive Windows levanta ``CaminhoInvalido``."""
        with pytest.raises(expected_exception=CaminhoInvalido):
            CaminhoRelativo(caminho_bruto="C:/Users/x")

    def test_rejeita_dois_pontos_em_qualquer_posicao(self) -> None:
        """``..`` em qualquer posição levanta ``TentativaDeSairDaRaiz``."""
        with pytest.raises(expected_exception=TentativaDeSairDaRaiz):
            CaminhoRelativo(caminho_bruto="../fora")
        with pytest.raises(expected_exception=TentativaDeSairDaRaiz):
            CaminhoRelativo(caminho_bruto="a/../b")

    def test_rejeita_nao_texto(self) -> None:
        """Argumento não textual levanta ``CaminhoInvalido``."""
        with pytest.raises(expected_exception=CaminhoInvalido):
            CaminhoRelativo(caminho_bruto=123)  # type: ignore[arg-type]


class TestCaminhoRelativoRaizENome:
    """Propriedades ``eh_raiz`` e ``nome``."""

    def test_ponto_eh_raiz(self) -> None:
        """``eh_raiz`` é ``True`` só para o caminho ``.``."""
        assert CaminhoRelativo(caminho_bruto=".").eh_raiz is True
        assert CaminhoRelativo(caminho_bruto="a").eh_raiz is False

    def test_nome_da_raiz_e_ponto(self) -> None:
        """``nome`` da raiz é ``.``."""
        assert CaminhoRelativo(caminho_bruto=".").nome == "."

    def test_nome_do_ultimo_segmento(self) -> None:
        """``nome`` devolve o último segmento do caminho."""
        assert CaminhoRelativo(caminho_bruto="a/b/c").nome == "c"
        assert CaminhoRelativo(caminho_bruto="a").nome == "a"


class TestResolverDentroDaRaiz:
    """Cálculo do caminho absoluto a partir da raiz configurada."""

    def test_raiz_absoluta_com_ponto(self) -> None:
        """Raiz absoluta + ``.`` devolve a própria raiz."""
        c = CaminhoRelativo(caminho_bruto=".")
        assert c.resolver_dentro_da_raiz(raiz="/data") == "/data"

    def test_raiz_absoluta_com_subpasta(self) -> None:
        """Raiz absoluta + subpasta concatena corretamente."""
        c = CaminhoRelativo(caminho_bruto="a/b")
        assert c.resolver_dentro_da_raiz(raiz="/data") == "/data/a/b"

    def test_raiz_relativa(self) -> None:
        """Raiz relativa mantém o caminho relativo."""
        c = CaminhoRelativo(caminho_bruto="a/b")
        assert c.resolver_dentro_da_raiz(raiz="data") == "data/a/b"

    def test_raiz_barra(self) -> None:
        """Raiz ``/`` gera caminho absoluto correto."""
        c = CaminhoRelativo(caminho_bruto="a/b")
        assert c.resolver_dentro_da_raiz(raiz="/") == "/a/b"

    def test_raiz_com_barra_final(self) -> None:
        """Raiz com barra final não duplica a barra."""
        c = CaminhoRelativo(caminho_bruto="a")
        assert c.resolver_dentro_da_raiz(raiz="/data/") == "/data/a"

    def test_raiz_vazia_rejeitada(self) -> None:
        """Raiz vazia levanta ``CaminhoInvalido``."""
        with pytest.raises(expected_exception=CaminhoInvalido):
            CaminhoRelativo(caminho_bruto="a").resolver_dentro_da_raiz(raiz="")


class TestEntradaArquivo:
    """Validação de ``EntradaArquivo``."""

    @staticmethod
    def _dt() -> datetime:
        """Datetime fixo em UTC para reuso nos testes."""
        return datetime(year=2026, month=1, day=1, tzinfo=UTC)

    def test_valida(self) -> None:
        """Entrada com todos os campos válidos instancia sem erro."""
        e = EntradaArquivo(
            nome="a.txt",
            caminho_arquivo=CaminhoRelativo(caminho_bruto="a.txt"),
            tamanho_bytes=10,
            eh_link_simbolico=False,
            data_modificacao=self._dt(),
        )
        assert e.eh_pasta is False

    def test_rejeita_nome_vazio(self) -> None:
        """``nome`` vazio levanta ``CaminhoInvalido``."""
        with pytest.raises(expected_exception=CaminhoInvalido):
            EntradaArquivo(
                nome="",
                caminho_arquivo=CaminhoRelativo(caminho_bruto="a"),
                tamanho_bytes=0,
                eh_link_simbolico=False,
                data_modificacao=self._dt(),
            )

    def test_rejeita_tamanho_negativo(self) -> None:
        """``tamanho_bytes`` negativo levanta ``CaminhoInvalido``."""
        with pytest.raises(expected_exception=CaminhoInvalido):
            EntradaArquivo(
                nome="a",
                caminho_arquivo=CaminhoRelativo(caminho_bruto="a"),
                tamanho_bytes=-1,
                eh_link_simbolico=False,
                data_modificacao=self._dt(),
            )

    def test_rejeita_data_sem_timezone(self) -> None:
        """``data_modificacao`` naive levanta ``CaminhoInvalido``."""
        with pytest.raises(expected_exception=CaminhoInvalido):
            EntradaArquivo(
                nome="a",
                caminho_arquivo=CaminhoRelativo(caminho_bruto="a"),
                tamanho_bytes=0,
                eh_link_simbolico=False,
                data_modificacao=datetime(year=2026, month=1, day=1),
            )


class TestPortaSistemaArquivos:
    """Contrato abstrato da porta de filesystem."""

    def test_nao_pode_ser_instanciada(self) -> None:
        """A classe é abstrata e não pode ser instanciada diretamente."""
        assert inspect.isabstract(PortaSistemaArquivos)


class TestDiretorio:
    """Construção básica de ``Diretorio``."""

    def test_simples(self) -> None:
        """Diretório vazio instancia sem erro."""
        d = Diretorio(
            caminho_pasta=CaminhoRelativo(caminho_bruto="."),
            itens_filhos=(),
        )
        assert not d.itens_filhos
