"""Varredura de diretórios em uma passada → `ResultadoDaBusca`."""

from __future__ import annotations

import os
import stat
from pathlib import Path

from backend.app.services.busca_arquivos.modelos import (
    ArquivoEncontrado,
    ConfiguracaoDeBusca,
    ResultadoDaBusca,
)

# ===========================================================================
# HELPERS (uma responsabilidade por função)
# ===========================================================================


def _eh_oculto(caminho: Path) -> bool:
    """Oculto = prefixo '.' (Unix/macOS) ou FILE_ATTRIBUTE_HIDDEN (Windows)."""
    if caminho.name.startswith("."):
        return True
    if os.name != "nt":
        return False
    try:
        info: os.stat_result = caminho.stat()
    except OSError:
        return False
    attrs: int = getattr(info, "st_file_attributes", 0)
    return bool(attrs & stat.FILE_ATTRIBUTE_HIDDEN)


def _profundidade_relativa(dirpath: str, raiz: str) -> int:
    """`raiz` → 0; `raiz/a` → 1; `raiz/a/b` → 2…."""
    rel: str = os.path.relpath(dirpath, raiz)
    return 0 if rel == "." else rel.count(os.sep) + 1


def _deve_pular_pasta(caminho: Path, configuracao: ConfiguracaoDeBusca) -> bool:
    """`True` se a pasta deve ser ignorada por nome, ou por ser oculta (se o opt-in não veio)."""
    if not configuracao.incluir_arquivos_ocultos and _eh_oculto(caminho):
        return True
    return caminho.name in configuracao.pastas_ignoradas


def _podar(
    dirnames: list[str],
    dirpath: str,
    configuracao: ConfiguracaoDeBusca,
    profundidade: int,
) -> None:
    """Podagem in-place. No limite de profundidade → esvazia (não desce mais)."""
    if profundidade >= configuracao.profundidade_maxima:
        dirnames[:] = []
        return
    dirnames[:] = [
        nome for nome in dirnames if not _deve_pular_pasta(Path(dirpath) / nome, configuracao)
    ]


def _arquivo_se_casa(
    dirpath: str,
    nome: str,
    configuracao: ConfiguracaoDeBusca,
    profundidade: int,
) -> ArquivoEncontrado | None:
    """Retorna o `ArquivoEncontrado` se a extensão casar, `None` caso contrário."""
    if Path(nome).suffix.lower() not in configuracao.extensoes_normalizadas:
        return None
    caminho: Path = Path(dirpath) / nome
    if not configuracao.incluir_arquivos_ocultos and _eh_oculto(caminho):
        return None
    try:
        info: os.stat_result = caminho.stat()
    except OSError:
        return None  # sumiu entre o walk e o stat, ou sem permissão
    return ArquivoEncontrado(
        caminho=caminho,
        tamanho_bytes=info.st_size,
        profundidade=profundidade,
        modificado_em_epoch=info.st_mtime,
    )


# ===========================================================================
# API PÚBLICA
# ===========================================================================


def buscar_arquivos(configuracao: ConfiguracaoDeBusca) -> ResultadoDaBusca:
    """Uma passada de `os.walk` com podagem de subpastas.

    Contadores:
      - `arquivos_analisados`: total de arquivos vistos (casem ou não a extensão).
      - `arquivos_encontrados`: só os que casaram.
      - `pastas_visitadas`: diretórios efetivamente percorridos (raiz conta como 1).
      - `truncada`: `True` se paramos em `limite_resultados`.

    `followlinks` reflete `seguir_symlinks`; `topdown=True` é obrigatório para
    que a podagem via `dirnames[:]` funcione.
    """
    raiz: str = os.path.normpath(os.fspath(configuracao.pasta_raiz))
    if not os.path.isdir(raiz):
        raise ValueError(f"Raiz não é uma pasta: {raiz}")

    resultado: ResultadoDaBusca = ResultadoDaBusca()

    for dirpath, dirnames, filenames in os.walk(
        top=raiz, topdown=True, followlinks=configuracao.seguir_symlinks
    ):
        profundidade: int = _profundidade_relativa(dirpath, raiz)
        _podar(dirnames, dirpath, configuracao, profundidade)
        resultado.pastas_visitadas += 1

        for nome in filenames:
            resultado.arquivos_analisados += 1
            achado: ArquivoEncontrado | None = _arquivo_se_casa(
                dirpath, nome, configuracao, profundidade)
            if achado is None:
                continue
            resultado.arquivos_encontrados.append(achado)
            if len(resultado.arquivos_encontrados) >= configuracao.limite_resultados:
                resultado.truncada = True
                return resultado

    return resultado
