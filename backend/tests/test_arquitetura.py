"""Guarda simples das dependências entre camadas."""

import ast
from pathlib import Path

SRC = Path(__file__).parents[1] / "src"


def test_dominio_e_puro() -> None:
    """O domínio não importa aplicação, adapters ou frameworks externos."""
    violacoes: list[str] = []
    proibidos = (
        "src.aplicacao",
        "src.adaptadores",
        "src.infraestrutura",
        "fastapi",
        "nicegui",
        "pydantic",
        "pydantic_settings",
        "pathlib",
    )
    for arquivo in (SRC / "dominio").rglob("*.py"):
        arvore = ast.parse(arquivo.read_text(encoding="utf-8"))
        for no in ast.walk(arvore):
            nomes: list[str] = []
            if isinstance(no, ast.Import):
                nomes = [alias.name for alias in no.names]
            elif isinstance(no, ast.ImportFrom) and no.module:
                nomes = [no.module]
            for nome in nomes:
                if nome.startswith(proibidos):
                    violacoes.append(f"{arquivo}:{nome}")
    assert not violacoes
