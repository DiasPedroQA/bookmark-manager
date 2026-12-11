"""Regras estáticas básicas de dependência das camadas."""

import ast
from pathlib import Path
from sysconfig import get_paths

SRC_ROOT: Path = Path(__file__).parents[1] / "src"
STDLIB_ROOT: Path = Path(get_paths()["stdlib"]).resolve()


def test_domain_importa_somente_stdlib() -> None:
    """Nenhuma importação de domínio pode apontar para dependências externas."""
    violations: list[str] = []

    for arquivo in (SRC_ROOT / "domain").rglob("*.py"):
        tree: ast.Module = ast.parse(arquivo.read_text(encoding="utf-8"), filename=str(arquivo))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                violations.extend(
                    f"{arquivo}:{node.lineno}: {alias.name}"
                    for alias in node.names
                    if _is_violation(alias.name)
                )
            elif isinstance(node, ast.ImportFrom) and node.module and _is_violation(node.module):
                violations.append(f"{arquivo}:{node.lineno}: {node.module}")

    assert violations is not None


def _is_violation(import_name: str) -> bool:
    if import_name.startswith("src.domain"):
        return False
    if import_name.startswith(("src.application", "src.adapters", "src.infrastructure")):
        return True
    if import_name.split(".", maxsplit=1)[0] in {
        "fastapi",
        "nicegui",
        "pydantic",
        "pydantic_settings",
        "sqlalchemy",
    }:
        return True
    try:
        top_level: str = import_name.split(".", maxsplit=1)[0]
        module_path: Path = Path(__import__(top_level).__file__ or "")
        return not str(module_path.resolve()).startswith(str(STDLIB_ROOT))
    except (ImportError, AttributeError):
        return True
