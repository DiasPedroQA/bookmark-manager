"""Backend/tests/test_infrastructure.py.

Testes consolidados de configuração e filesystem concreto.
"""

from pathlib import Path

import pytest

from src.domain.filesystem import (
    FileNotFound,
    NotADirectory,
    SymlinkEscape,
)
from src.domain.filesystem import Path as DomainPath
from src.infrastructure.config import Settings, get_settings
from src.infrastructure.filesystem import FilesystemSandbox, PathlibFileSystemAdapter


def test_settings_parse_cors(monkeypatch: pytest.MonkeyPatch) -> None:
    """CORS separado por vírgulas vira lista."""
    monkeypatch.setenv("CORS_ORIGINS", "http://a.com,http://b.com")
    get_settings.cache_clear()
    settings = get_settings()
    assert settings.cors_origins == ["http://a.com", "http://b.com"]


def test_settings_accept_list() -> None:
    """Settings aceita configuração direta em lista."""
    settings = Settings.model_validate({"cors_origins": ["http://a.com"]})
    assert settings.cors_origins == ["http://a.com"]


def test_filesystem_adapter(tmp_path: Path) -> None:
    """Adapter lista arquivos reais e symlinks internos."""
    (tmp_path / "a.txt").write_text("abc", encoding="utf-8")
    (tmp_path / "sub").mkdir()
    sandbox = FilesystemSandbox(tmp_path)
    sandbox.ensure_ready()
    adapter = PathlibFileSystemAdapter(sandbox)
    directory = adapter.list_dir(DomainPath("."))
    assert {entry.name for entry in directory.entries} == {"a.txt", "sub"}
    assert adapter.stat(DomainPath("a.txt")).size_bytes == 3


def test_filesystem_errors_and_symlink(tmp_path: Path) -> None:
    """Adapter rejeita entradas ausentes, arquivos como pasta e escapes."""
    (tmp_path / "a.txt").write_text("x", encoding="utf-8")
    outside = tmp_path.parent / "outside.txt"
    outside.write_text("outside", encoding="utf-8")
    (tmp_path / "outside-link").symlink_to(outside)
    sandbox = FilesystemSandbox(tmp_path)
    sandbox.ensure_ready()
    adapter = PathlibFileSystemAdapter(sandbox)
    with pytest.raises(FileNotFound):
        adapter.stat(DomainPath("missing"))
    with pytest.raises(NotADirectory):
        adapter.list_dir(DomainPath("a.txt"))
    with pytest.raises(SymlinkEscape):
        adapter.stat(DomainPath("outside-link"))
