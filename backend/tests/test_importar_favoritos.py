"""Testes do caso de uso e da rota de importação."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.aplicacao.importar_favoritos import (
    TAMANHO_MAXIMO_EM_BYTES,
    ArquivoInvalido,
    ArquivoMuitoGrande,
    importar_favoritos,
)
from src.infraestrutura.aplicacao_web import criar_aplicacao

HTML_VALIDO: bytes = '<DL><DT><A HREF="https://exemplo.com">Início</A></DL>'.encode()


@pytest.fixture
def cliente(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """Aplicação apontando para uma pasta temporária."""
    monkeypatch.setenv("PASTA_RAIZ", str(tmp_path))
    return TestClient(criar_aplicacao(), base_url="http://127.0.0.1")


@pytest.mark.parametrize("nome", ["favoritos.html", "FAVORITOS.HTM"])
def test_importar_deve_aceitar_html_e_htm(nome: str) -> None:
    """A extensão não diferencia maiúsculas."""
    assert importar_favoritos(nome, HTML_VALIDO)[0].titulo == "Início"


@pytest.mark.parametrize(
    ("nome", "conteudo"),
    [("favoritos.txt", HTML_VALIDO), ("favoritos.html", b""), ("favoritos.html", b"\xff\xfe\xfa")],
)
def test_importar_deve_recusar_arquivo_invalido(nome: str, conteudo: bytes) -> None:
    """Extensão errada, arquivo vazio e codificação errada são recusados."""
    with pytest.raises(ArquivoInvalido):
        importar_favoritos(nome, conteudo)


def test_importar_deve_recusar_arquivo_acima_do_limite() -> None:
    """O limite é de 10 MB."""
    with pytest.raises(ArquivoMuitoGrande):
        importar_favoritos("favoritos.html", b"a" * (TAMANHO_MAXIMO_EM_BYTES + 1))


def test_rota_de_importacao_deve_devolver_os_favoritos(cliente: TestClient) -> None:
    """O envio pela API traz a lista lida."""
    resposta = cliente.post("/api/importar", files={"arquivo": ("favoritos.html", HTML_VALIDO)})

    assert resposta.status_code == 200
    assert resposta.json() == [
        {"titulo": "Início", "url": "https://exemplo.com", "pasta": [], "data_adicao": ""}
    ]


@pytest.mark.parametrize(
    ("nome", "conteudo", "status"),
    [
        ("notas.txt", HTML_VALIDO, 400),
        ("favoritos.html", b"a" * (TAMANHO_MAXIMO_EM_BYTES + 1), 413),
    ],
)
def test_rota_de_importacao_deve_explicar_a_recusa(
    cliente: TestClient, nome: str, conteudo: bytes, status: int
) -> None:
    """Cada recusa tem o seu código e uma mensagem."""
    resposta = cliente.post("/api/importar", files={"arquivo": (nome, conteudo)})

    assert resposta.status_code == status
    assert resposta.json()["detail"]
