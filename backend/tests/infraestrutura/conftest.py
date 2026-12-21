"""Fixtures compartilhadas pelos testes de infraestrutura."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from src.infraestrutura.configuracoes import obter_configuracoes
from src.infraestrutura.repositorio_favoritos_sqlite import (
    AdaptadorRepositorioFavoritosSQLite,
)

_VARIAVEIS_CONFIG = (
    "FILESYSTEM_ROOT",
    "UI_ENABLED",
    "API_PREFIX",
    "LOG_LEVEL",
    "MAX_UPLOAD_BYTES",
    "CORS_ORIGINS",
    "BOOKMARKS_DB_PATH",
)


@pytest.fixture
def repo(tmp_path: Path) -> AdaptadorRepositorioFavoritosSQLite:
    """Repositório SQLite em banco temporário já preparado."""
    r = AdaptadorRepositorioFavoritosSQLite(tmp_path / "fav.db")
    r.preparar()
    return r


@pytest.fixture
def config_limpa(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[None]:
    """Isola testes de configuração: cwd em ``tmp_path``, sem env vars, cache zerado."""
    monkeypatch.chdir(tmp_path)
    for var in _VARIAVEIS_CONFIG:
        monkeypatch.delenv(var, raising=False)
    obter_configuracoes.cache_clear()
    yield
    obter_configuracoes.cache_clear()
