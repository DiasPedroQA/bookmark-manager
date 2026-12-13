"""Backend/tests/test_architecture.py.

Guarda simples das dependências entre camadas.
"""

import ast
from pathlib import Path

SRC = Path(__file__).parents[1] / "src"


def test_domain_is_pure() -> None:
    """Domain não importa camadas externas ou frameworks."""
    violations: list[str] = []
    forbidden = (
        "src.application",
        "src.adapters",
        "src.infrastructure",
        "fastapi",
        "nicegui",
        "pydantic",
        "pydantic_settings",
        "pathlib",
    )
    for file in (SRC / "domain").rglob("*.py"):
        tree = ast.parse(file.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module]
            else:
                continue
            for name in names:
                if name.startswith(forbidden):
                    violations.append(f"{file}:{name}")
    assert not violations
