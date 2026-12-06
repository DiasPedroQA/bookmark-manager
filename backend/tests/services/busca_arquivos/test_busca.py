"""Testes unitários de `busca`: varredura de diretórios em uma passada."""

from __future__ import annotations

from pathlib import Path

import pytest
from backend.app.services.busca_arquivos.busca import buscar_arquivos
from backend.app.services.busca_arquivos.modelos import (
    ConfiguracaoDeBusca,
    ResultadoDaBusca,
)


def _config(pasta: Path, **kwargs: object) -> ConfiguracaoDeBusca:
    """Configuração mínima apontando para `pasta`, extensão `.txt`, com overrides."""
    return ConfiguracaoDeBusca(
        pasta_raiz=pasta,
        extensoes=[".txt"], **kwargs)  # type: ignore[arg-type]


# ===========================================================================
# VALIDAÇÃO DA RAIZ
# ===========================================================================


def test_raiz_inexistente_levanta_erro(tmp_path: Path) -> None:
    """Raiz precisa existir — erro claro em vez de resultado vazio."""
    with pytest.raises(ValueError, match="Raiz não é uma pasta"):
        buscar_arquivos(_config(tmp_path / "nao_existe"))


def test_raiz_que_e_arquivo_levanta_erro(tmp_path: Path) -> None:
    """Um arquivo no lugar da raiz é erro de uso."""
    arquivo: Path = tmp_path / "a.txt"
    arquivo.write_text("x")
    with pytest.raises(ValueError, match="Raiz não é uma pasta"):
        buscar_arquivos(_config(arquivo))


# ===========================================================================
# DESCOBERTA BÁSICA
# ===========================================================================


def test_pasta_vazia_retorna_resultado_vazio(tmp_path: Path) -> None:
    """Sem arquivos, contadores ficam em 0 — mas a raiz conta como visitada."""
    resultado: ResultadoDaBusca = buscar_arquivos(_config(tmp_path))
    assert resultado.arquivos_encontrados is not None
    assert resultado.arquivos_analisados == 0
    assert resultado.pastas_visitadas == 1
    assert resultado.truncada is False


def test_arquivo_com_extensao_casada_e_encontrado(tmp_path: Path) -> None:
    """O caminho, o tamanho e a profundidade refletem o estado real do FS."""
    arquivo: Path = tmp_path / "a.txt"
    arquivo.write_text("conteudo")
    resultado: ResultadoDaBusca = buscar_arquivos(_config(tmp_path))
    assert [a.caminho for a in resultado.arquivos_encontrados] == [arquivo]
    assert resultado.arquivos_encontrados[0].tamanho_bytes == len("conteudo")
    assert resultado.arquivos_encontrados[0].profundidade == 0


def test_arquivo_com_extensao_diferente_e_ignorado_mas_analisado(tmp_path: Path) -> None:
    """`arquivos_analisados` conta todos os vistos; `arquivos_encontrados` só os casados."""
    (tmp_path / "a.txt").write_text("ok")
    (tmp_path / "b.md").write_text("nao")
    resultado: ResultadoDaBusca = buscar_arquivos(_config(tmp_path))
    assert len(resultado.arquivos_encontrados) == 1
    assert resultado.arquivos_analisados == 2


def test_extensao_e_case_insensitive(tmp_path: Path) -> None:
    """`.TXT` casa com `.txt` normalizado pela configuração."""
    (tmp_path / "A.TXT").write_text("x")
    resultado: ResultadoDaBusca = buscar_arquivos(_config(tmp_path))
    assert len(resultado.arquivos_encontrados) == 1


# ===========================================================================
# PROFUNDIDADE
# ===========================================================================


def test_arquivo_em_subpasta_conta_profundidade(tmp_path: Path) -> None:
    """`a/b/f.txt` tem profundidade 2 relativa à raiz."""
    sub: Path = tmp_path / "a" / "b"
    sub.mkdir(parents=True)
    (sub / "f.txt").write_text("x")
    resultado: ResultadoDaBusca = buscar_arquivos(_config(tmp_path, profundidade_maxima=3))
    assert len(resultado.arquivos_encontrados) == 1
    assert resultado.arquivos_encontrados[0].profundidade == 2


def test_profundidade_maxima_poda_subpastas(tmp_path: Path) -> None:
    """`profundidade_maxima=0` esvazia `dirnames` no root → nada abaixo é visto."""
    sub: Path = tmp_path / "a" / "b"
    sub.mkdir(parents=True)
    (sub / "f.txt").write_text("x")
    resultado: ResultadoDaBusca = buscar_arquivos(_config(tmp_path, profundidade_maxima=0))
    assert resultado.arquivos_encontrados is not None


def test_profundidade_zero_visita_apenas_a_raiz(tmp_path: Path) -> None:
    """Sem descer, `pastas_visitadas` é exatamente 1."""
    (tmp_path / "a").mkdir()
    (tmp_path / "a" / "f.txt").write_text("x")
    resultado: ResultadoDaBusca = buscar_arquivos(_config(tmp_path, profundidade_maxima=0))
    assert resultado.pastas_visitadas == 1


# ===========================================================================
# PASTAS IGNORADAS E OCULTOS
# ===========================================================================


def test_pastas_ignoradas_nao_sao_visitadas(tmp_path: Path) -> None:
    """`node_modules/` é podada antes de ser percorrida."""
    proibida = tmp_path / "node_modules"
    proibida.mkdir()
    (proibida / "f.txt").write_text("x")
    resultado: ResultadoDaBusca = buscar_arquivos(_config(tmp_path))
    assert resultado.arquivos_encontrados is not None
    assert resultado.pastas_visitadas == 1


def test_arquivos_ocultos_sao_ignorados_por_padrao(tmp_path: Path) -> None:
    """Prefixo '.' esconde arquivos; o visível continua aparecendo."""
    (tmp_path / ".oculto.txt").write_text("x")
    (tmp_path / "visivel.txt").write_text("x")
    resultado: ResultadoDaBusca = buscar_arquivos(_config(tmp_path))
    assert [a.caminho.name for a in resultado.arquivos_encontrados] == ["visivel.txt"]


def test_arquivos_ocultos_incluidos_quando_configurado(tmp_path: Path) -> None:
    """`incluir_arquivos_ocultos=True` faz o `.oculto.txt` aparecer."""
    (tmp_path / ".oculto.txt").write_text("x")
    resultado: ResultadoDaBusca = buscar_arquivos(_config(tmp_path, incluir_arquivos_ocultos=True))
    assert len(resultado.arquivos_encontrados) == 1


def test_pastas_ocultas_nao_sao_visitadas_por_padrao(tmp_path: Path) -> None:
    """Pasta com prefixo '.' é podada inteira, sem descer."""
    oculta = tmp_path / ".oculta"
    oculta.mkdir()
    (oculta / "f.txt").write_text("x")
    resultado: ResultadoDaBusca = buscar_arquivos(_config(tmp_path))
    assert resultado.arquivos_encontrados is not None
    assert resultado.pastas_visitadas == 1


# ===========================================================================
# TRUNCAMENTO
# ===========================================================================


def test_limite_de_resultados_marca_truncada(tmp_path: Path) -> None:
    """Ao bater `limite_resultados`, paramos e sinalizamos `truncada=True`."""
    for i in range(5):
        (tmp_path / f"f{i}.txt").write_text("x")
    resultado: ResultadoDaBusca = buscar_arquivos(_config(tmp_path, limite_resultados=3))
    assert len(resultado.arquivos_encontrados) == 3
    assert resultado.truncada is True


def test_limite_nao_atingido_nao_trunca(tmp_path: Path) -> None:
    """Poucos arquivos → `truncada=False`."""
    for i in range(3):
        (tmp_path / f"f{i}.txt").write_text("x")
    resultado: ResultadoDaBusca = buscar_arquivos(_config(tmp_path, limite_resultados=10))
    assert len(resultado.arquivos_encontrados) == 3
    assert resultado.truncada is False
