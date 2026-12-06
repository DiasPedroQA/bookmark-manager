"""Constantes compartilhadas do serviço de busca de arquivos."""

from __future__ import annotations

# Pastas ignoradas por padrão em qualquer varredura (build, cache, VCS, venv).
PASTAS_IGNORADAS_PADRAO: frozenset[str] = frozenset(
    {
        "node_modules",
        "__pycache__",
        ".git",
        ".venv",
    }
)
