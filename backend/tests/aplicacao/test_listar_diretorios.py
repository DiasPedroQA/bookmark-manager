# pylint: disable=line-too-long

"""Testes do caso de uso ListarDiretorios."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from src.aplicacao.listar_diretorios import (
    InformacaoEntradaArquivo,
    ListarDiretorios,
    ResultadoListagemDiretorio,
)
from src.dominio.sistema_arquivos import (
    CaminhoInexistente,
    CaminhoInvalido,
    CaminhoRelativo,
    Diretorio,
    EntradaArquivo,
    TentativaDeSairDaRaiz,
)
from tests.aplicacao.conftest import PortaSistemaArquivosFake

_DT = datetime(year=2026, month=1, day=1, hour=12, minute=0, second=0, tzinfo=UTC)


def _entrada(
    nome: str,
    *,
    eh_pasta: bool = False,
    eh_link: bool = False,
    tamanho: int = 0,
    caminho: str | None = None,
) -> EntradaArquivo:
    """Atalho para construir ``EntradaArquivo`` com defaults neutros."""
    return EntradaArquivo(
        nome=nome,
        caminho_arquivo=CaminhoRelativo(caminho_bruto=caminho or f"dir/{nome}"),
        tamanho_bytes=tamanho,
        eh_link_simbolico=eh_link,
        data_modificacao=_DT,
        eh_pasta=eh_pasta,
    )


class TestOrdenacao:
    """Ordenação aplicada pelo caso de uso."""

    def test_pastas_antes_de_arquivos(self, porta_fake: PortaSistemaArquivosFake) -> None:
        """Pastas aparecem antes dos arquivos."""
        porta_fake.configurar(
            caminho=".",
            diretorio=Diretorio(
                caminho_pasta=CaminhoRelativo(caminho_bruto="."),
                itens_filhos=(
                    _entrada("z.txt"),
                    _entrada("a.txt"),
                    _entrada("PastaB", eh_pasta=True),
                    _entrada("pastaA", eh_pasta=True),
                ),
            ),
        )
        r: ResultadoListagemDiretorio = ListarDiretorios(porta_sistema_arquivos=porta_fake).listar_diretorio(
            caminho_relativo="."
        )
        assert [e.nome for e in r.itens_filhos] == [
            "pastaA",
            "PastaB",
            "a.txt",
            "z.txt",
        ]

    def test_desempate_por_nome_original(self, porta_fake: PortaSistemaArquivosFake) -> None:
        """Empate case-insensitive desempata pela caixa original."""
        porta_fake.configurar(
            caminho=".",
            diretorio=Diretorio(
                caminho_pasta=CaminhoRelativo(caminho_bruto="."),
                itens_filhos=(
                    _entrada("pasta", eh_pasta=True),
                    _entrada("Pasta", eh_pasta=True),
                ),
            ),
        )
        r: ResultadoListagemDiretorio = ListarDiretorios(porta_sistema_arquivos=porta_fake).listar_diretorio(
            caminho_relativo="."
        )
        assert [e.nome for e in r.itens_filhos] == [
            "Pasta",
            "pasta",
        ]


class TestConversao:
    """Conversão de ``EntradaArquivo`` para ``InformacaoEntradaArquivo``."""

    def test_converte_todos_os_campos(self, porta_fake: PortaSistemaArquivosFake) -> None:
        """Todos os campos são transportados para o DTO de saída."""
        porta_fake.configurar(
            caminho=".",
            diretorio=Diretorio(
                caminho_pasta=CaminhoRelativo(caminho_bruto="."),
                itens_filhos=(
                    _entrada(
                        "a.txt",
                        eh_link=True,
                        tamanho=42,
                        caminho="dir/a.txt",
                    ),
                ),
            ),
        )
        r: ResultadoListagemDiretorio = ListarDiretorios(porta_sistema_arquivos=porta_fake).listar_diretorio(
            caminho_relativo="."
        )
        item: InformacaoEntradaArquivo = r.itens_filhos[0]
        assert item.nome == "a.txt"
        assert item.caminho_relativo == "dir/a.txt"
        assert item.tamanho_bytes == 42
        assert item.eh_pasta is False
        assert item.eh_link_simbolico is True
        assert item.data_modificacao_iso == _DT.isoformat()

    def test_total_coincide_com_len(self, porta_fake: PortaSistemaArquivosFake) -> None:
        """``total`` é igual ao tamanho da lista ``itens_filhos``."""
        porta_fake.configurar(
            caminho=".",
            diretorio=Diretorio(
                caminho_pasta=CaminhoRelativo(caminho_bruto="."),
                itens_filhos=(_entrada("a"), _entrada("b")),
            ),
        )
        r: ResultadoListagemDiretorio = ListarDiretorios(porta_sistema_arquivos=porta_fake).listar_diretorio(
            caminho_relativo="."
        )
        assert r.total == len(r.itens_filhos) == 2

    def test_diretorio_vazio(self, porta_fake: PortaSistemaArquivosFake) -> None:
        """Diretório vazio devolve lista vazia e ``total == 0``."""
        porta_fake.configurar(
            caminho=".",
            diretorio=Diretorio(
                caminho_pasta=CaminhoRelativo(caminho_bruto="."),
                itens_filhos=(),
            ),
        )
        r: ResultadoListagemDiretorio = ListarDiretorios(porta_sistema_arquivos=porta_fake).listar_diretorio(
            caminho_relativo="."
        )
        assert not r.itens_filhos
        assert r.total == 0

    def test_caminho_pasta_repassado(self, porta_fake: PortaSistemaArquivosFake) -> None:
        """``caminho_pasta`` vem direto do repositório."""
        porta_fake.configurar(
            caminho="sub",
            diretorio=Diretorio(
                caminho_pasta=CaminhoRelativo(caminho_bruto="sub"),
                itens_filhos=(),
            ),
        )
        r: ResultadoListagemDiretorio = ListarDiretorios(porta_sistema_arquivos=porta_fake).listar_diretorio(
            caminho_relativo="sub"
        )
        assert r.caminho_pasta == "sub"


class TestErros:
    """Propagação de erros de domínio pela camada de aplicação."""

    def test_tentativa_de_sair_da_raiz_propaga(self, porta_fake: PortaSistemaArquivosFake) -> None:
        """Caminho com ``..`` levanta ``TentativaDeSairDaRaiz``."""
        with pytest.raises(expected_exception=TentativaDeSairDaRaiz):
            ListarDiretorios(porta_sistema_arquivos=porta_fake).listar_diretorio(caminho_relativo="../fora")

    def test_caminho_invalido_propaga(self, porta_fake: PortaSistemaArquivosFake) -> None:
        """Caminho absoluto levanta ``CaminhoInvalido``."""
        with pytest.raises(expected_exception=CaminhoInvalido):
            ListarDiretorios(porta_sistema_arquivos=porta_fake).listar_diretorio(caminho_relativo="/etc/passwd")

    def test_caminho_inexistente_propaga(self, porta_fake: PortaSistemaArquivosFake) -> None:
        """Caminho não configurado no fake levanta ``CaminhoInexistente``."""
        with pytest.raises(expected_exception=CaminhoInexistente):
            ListarDiretorios(porta_sistema_arquivos=porta_fake).listar_diretorio(caminho_relativo="nao_existe")
