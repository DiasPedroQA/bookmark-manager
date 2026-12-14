"""Testes consolidados de configuração e filesystem concreto."""

import os
from pathlib import Path

import pytest

from src.dominio.arquivos import (
    CaminhoEsperadoDiretorio,
    CaminhoInexistente,
    CaminhoRelativo,
)
from src.infraestrutura.arquivos import (
    AdaptadorSistemaArquivosPathlib,
    RaizSistemaArquivos,
)
from src.infraestrutura.configuracoes import (
    ConfiguracoesAplicacao,
    obter_configuracoes,
)


def test_configuracoes_analisa_cors(monkeypatch: pytest.MonkeyPatch) -> None:
    """CORS separado por vírgulas vira lista."""
    monkeypatch.setenv("CORS_ORIGINS", "http://a.com,http://b.com")
    obter_configuracoes.cache_clear()
    configuracoes = obter_configuracoes()
    assert configuracoes.origens_cors == ["http://a.com", "http://b.com"]


def test_configuracoes_aceita_lista() -> None:
    """Configuração aceita lista diretamente."""
    configuracoes = ConfiguracoesAplicacao.model_validate({"origens_cors": ["http://a.com"]})
    assert configuracoes.origens_cors == ["http://a.com"]


def test_adapter_lista_arquivos(tmp_path: Path) -> None:
    """Adapter lista arquivos reais."""
    (tmp_path / "a.txt").write_text("abc", encoding="utf-8")
    (tmp_path / "sub").mkdir()
    raiz = RaizSistemaArquivos(tmp_path)
    raiz.preparar()
    adapter = AdaptadorSistemaArquivosPathlib(raiz)
    diretorio = adapter.listar_diretorio(CaminhoRelativo(caminho_bruto="."))
    assert {entrada.nome for entrada in diretorio.itens_filhos} == {"a.txt", "sub"}
    arquivo_a = next(entrada for entrada in diretorio.itens_filhos if entrada.nome == "a.txt")
    assert arquivo_a.tamanho_bytes == 3


def test_adapter_rejeita_erros(tmp_path: Path) -> None:
    """Adapter rejeita ausência e caminho que não é diretório."""
    (tmp_path / "a.txt").write_text("x", encoding="utf-8")
    raiz = RaizSistemaArquivos(tmp_path)
    raiz.preparar()
    adapter = AdaptadorSistemaArquivosPathlib(raiz)
    with pytest.raises(CaminhoInexistente):
        adapter.listar_diretorio(CaminhoRelativo(caminho_bruto="missing"))
    with pytest.raises(CaminhoEsperadoDiretorio):
        adapter.listar_diretorio(CaminhoRelativo(caminho_bruto="a.txt"))


def _criar_adapter(pasta_raiz: Path) -> AdaptadorSistemaArquivosPathlib:
    """Monta o adapter apontando para uma raiz real em disco."""
    raiz = RaizSistemaArquivos(pasta_raiz)
    raiz.preparar()
    return AdaptadorSistemaArquivosPathlib(raiz)


def _nomes_listados(adapter: AdaptadorSistemaArquivosPathlib, caminho: str = ".") -> set[str]:
    """Retorna os nomes das entradas listadas no caminho informado."""
    diretorio = adapter.listar_diretorio(CaminhoRelativo(caminho_bruto=caminho))
    return {entrada.nome for entrada in diretorio.itens_filhos}


def test_adapter_oculta_symlink_externo(tmp_path: Path) -> None:
    """Symlinks (arquivo ou pasta) que apontam para fora da raiz não aparecem."""
    pasta_raiz = tmp_path / "raiz"
    pasta_raiz.mkdir()
    pasta_externa = tmp_path / "externo"
    pasta_externa.mkdir()
    (pasta_externa / "segredo.txt").write_text("segredo", encoding="utf-8")
    (pasta_raiz / "a.txt").write_text("x", encoding="utf-8")
    (pasta_raiz / "link-arquivo-externo").symlink_to(pasta_externa / "segredo.txt")
    (pasta_raiz / "link-pasta-externa").symlink_to(pasta_externa, target_is_directory=True)

    assert _nomes_listados(_criar_adapter(pasta_raiz)) == {"a.txt"}


def test_adapter_lista_symlink_interno(tmp_path: Path) -> None:
    """Symlink que aponta para dentro da raiz é listado e marcado como link."""
    (tmp_path / "a.txt").write_text("abc", encoding="utf-8")
    (tmp_path / "atalho.txt").symlink_to(tmp_path / "a.txt")

    diretorio = _criar_adapter(tmp_path).listar_diretorio(CaminhoRelativo(caminho_bruto="."))
    entradas = {entrada.nome: entrada for entrada in diretorio.itens_filhos}

    assert set(entradas) == {"a.txt", "atalho.txt"}
    assert entradas["atalho.txt"].eh_link_simbolico is True
    assert entradas["a.txt"].eh_link_simbolico is False
    assert entradas["atalho.txt"].tamanho_bytes == 3


def test_adapter_tolera_symlink_quebrado(tmp_path: Path) -> None:
    """Symlink quebrado não derruba a listagem dos demais arquivos."""
    (tmp_path / "a.txt").write_text("x", encoding="utf-8")
    (tmp_path / "quebrado").symlink_to(tmp_path / "nao-existe")

    assert "a.txt" in _nomes_listados(_criar_adapter(tmp_path))


@pytest.mark.skipif(os.name == "nt", reason="raiz '/' só existe em sistemas POSIX")
def test_adapter_aceita_raiz_do_sistema(tmp_path: Path) -> None:
    """Com raiz '/', subpastas válidas podem ser listadas."""
    (tmp_path / "a.txt").write_text("x", encoding="utf-8")
    caminho_real = Path(os.path.realpath(tmp_path))
    adapter = _criar_adapter(Path("/"))
    assert "a.txt" in _nomes_listados(adapter, caminho_real.relative_to("/").as_posix())
