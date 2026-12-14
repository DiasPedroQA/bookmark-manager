"""Testes consolidados dos casos de uso."""

import pytest

from src.aplicacao.arquivos import ListarDiretorios
from src.aplicacao.favoritos import (
    ArquivoFavoritoInvalido,
    ArquivoFavoritoMuitoGrande,
    ExportarFavoritos,
    FormatoExportacaoNaoSuportado,
    ImportarFavoritos,
    ItemExportacaoFavorito,
)
from src.dominio.arquivos import (
    CaminhoEsperadoDiretorio,
    CaminhoInexistente,
    TentativaDeSairDaRaiz,
)
from tests.simulacoes import SistemaArquivosEmMemoria


def test_lista_diretorio_ordenado() -> None:
    """Pastas aparecem primeiro e nomes são case-insensitive."""
    sistema = SistemaArquivosEmMemoria()
    sistema.adicionar_diretorio("Zebra")
    sistema.adicionar_diretorio("abelha")
    sistema.adicionar_arquivo("A.txt")
    sistema.adicionar_arquivo("b.txt")

    listagem = ListarDiretorios(sistema).listar_diretorio(".")

    assert [entrada.nome for entrada in listagem.itens_filhos] == [
        "abelha",
        "Zebra",
        "A.txt",
        "b.txt",
    ]


def test_lista_diretorio_rejeita_erros() -> None:
    """Caminhos inválidos e inexistentes são rejeitados."""
    sistema = SistemaArquivosEmMemoria()
    sistema.adicionar_arquivo("arquivo.txt")

    with pytest.raises(CaminhoInexistente):
        ListarDiretorios(sistema).listar_diretorio("missing")
    with pytest.raises(CaminhoEsperadoDiretorio):
        ListarDiretorios(sistema).listar_diretorio("arquivo.txt")
    with pytest.raises(TentativaDeSairDaRaiz):
        ListarDiretorios(sistema).listar_diretorio("../etc")


def test_importacao_preserva_pastas_aninhadas() -> None:
    """A importação preserva a hierarquia de pastas."""
    html = b"<DL><H3>Tech</H3><DL><H3>Python</H3><DL><A HREF='https://x'>X</A></DL></DL></DL>"
    resultado = ImportarFavoritos().importar_html(
        nome_arquivo="favoritos.html",
        conteudo=html,
        tamanho_maximo_upload=1024,
    )
    assert resultado.favoritos[0].caminho_da_pasta == ("Tech", "Python")


@pytest.mark.parametrize(
    ("nome_arquivo", "conteudo", "limite", "erro"),
    [
        ("x.txt", b"x", 100, ArquivoFavoritoInvalido),
        ("x.html", b"", 100, ArquivoFavoritoInvalido),
        ("x.html", b"\xff", 100, ArquivoFavoritoInvalido),
        ("x.html", b"123", 2, ArquivoFavoritoMuitoGrande),
    ],
)
def test_importacao_rejeita_arquivos_invalidos(
    nome_arquivo: str,
    conteudo: bytes,
    limite: int,
    erro: type[Exception],
) -> None:
    """Validações de arquivo são aplicadas."""
    with pytest.raises(erro):
        ImportarFavoritos().importar_html(
            nome_arquivo=nome_arquivo,
            conteudo=conteudo,
            tamanho_maximo_upload=limite,
        )


def test_exportacao_e_protecao_formula() -> None:
    """JSON, CSV e Markdown são exportados com proteção CSV."""
    favoritos = (
        ItemExportacaoFavorito(
            titulo="=SUM(A1)",
            url="https://example.com",
        ),
    )
    assert "https://example.com" in ExportarFavoritos().exportar(
        favoritos=favoritos,
        formato_exportacao="json",
    )
    texto_csv = ExportarFavoritos().exportar(
        favoritos=favoritos,
        formato_exportacao="csv",
    )
    assert "'=SUM(A1)" in texto_csv
    markdown = ExportarFavoritos().exportar(
        favoritos=favoritos,
        formato_exportacao="markdown",
    )
    assert markdown.startswith("# Favoritos Exportados")
    with pytest.raises(FormatoExportacaoNaoSuportado):
        ExportarFavoritos().exportar(
            favoritos=favoritos,
            formato_exportacao="xml",
        )
