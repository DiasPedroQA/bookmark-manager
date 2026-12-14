"""Garante que os comandos instaláveis apontam para funções existentes."""

import importlib
import tomllib
from pathlib import Path

ARQUIVO_PYPROJECT = Path(__file__).resolve().parents[1] / "pyproject.toml"


def test_scripts_de_console_apontam_para_funcoes_existentes() -> None:
    """Cada entrada de [project.scripts] deve importar e ser chamável."""
    configuracao = tomllib.loads(ARQUIVO_PYPROJECT.read_text(encoding="utf-8"))
    scripts: dict[str, str] = configuracao["project"]["scripts"]
    assert scripts, "nenhum script de console declarado"
    for nome_comando, alvo in scripts.items():
        nome_modulo, nome_funcao = alvo.split(":")
        modulo = importlib.import_module(nome_modulo)
        assert callable(getattr(modulo, nome_funcao, None)), f"{nome_comando} -> {alvo}"
