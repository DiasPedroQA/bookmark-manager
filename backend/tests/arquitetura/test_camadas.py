"""Testes que garantem a direção das dependências entre camadas."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

_SRC = Path(__file__).resolve().parents[2] / "src"

_REGRAS: dict[str, set[str]] = {
    "dominio": {"aplicacao", "infraestrutura", "adaptadores"},
    "aplicacao": {"infraestrutura", "adaptadores"},
    "infraestrutura": {"adaptadores"},
    "adaptadores": set(),
}


def _arquivos_do_pacote(pacote: str) -> list[Path]:
    """Lista todos os ``.py`` sob ``src/<pacote>/``."""
    return sorted((_SRC / pacote).rglob("*.py"))


def _pacotes_importados(caminho: Path) -> set[str]:
    """Extrai nomes de pacote (``src.<pacote>``) importados pelo arquivo."""
    arvore = ast.parse(caminho.read_text(encoding="utf-8"))
    resultado: set[str] = set()
    for node in ast.walk(arvore):
        if isinstance(node, ast.Import):
            for alias in node.names:
                partes = alias.name.split(".")
                if len(partes) >= 2 and partes[0] == "src":
                    resultado.add(partes[1])
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                partes = node.module.split(".")
                if len(partes) >= 2 and partes[0] == "src":
                    resultado.add(partes[1])
    return resultado


def _encontrar_violacoes() -> list[tuple[str, str, str]]:
    """Lista ``(pacote_origem, arquivo_relativo, pacote_proibido)``."""
    violacoes: list[tuple[str, str, str]] = []
    for pacote, proibidos in _REGRAS.items():
        if not proibidos:
            continue
        for arquivo in _arquivos_do_pacote(pacote):
            importados = _pacotes_importados(arquivo)
            for proibido in proibidos & importados:
                violacoes.append(
                    (
                        pacote,
                        str(arquivo.relative_to(_SRC)),
                        proibido,
                    )
                )
    return violacoes


class TestDirecaoDeDependencias:
    """Regra hexagonal: camadas externas conhecem as internas, não o contrário."""

    def test_nenhuma_camada_importa_camada_proibida(self) -> None:
        """``dominio`` não importa de fora; ``aplicacao`` não importa de infra/adapter; etc."""
        violacoes = _encontrar_violacoes()
        if violacoes:
            linhas = [f"  {arq} (camada '{pkg}') importa '{proibido}'" for pkg, arq, proibido in violacoes]
            pytest.fail("Violações de camada encontradas:\n" + "\n".join(linhas))
