"""Testes de integração do adapter pathlib."""

from pathlib import Path as StdlibPath

import pytest

from src.domain.arquivos.entities.directory import Directory
from src.domain.arquivos.entities.file import FileEntry
from src.domain.arquivos.exceptions.file_errors import (
    FileNotFound,
    NotADirectory,
    SymlinkEscape,
)
from src.domain.arquivos.value_objects.path import Path
from src.infrastructure.filesystem.pathlib_adapter import PathlibFileSystemAdapter
from src.infrastructure.filesystem.sandbox import FilesystemSandbox


def adapter(tmp_path: StdlibPath) -> PathlibFileSystemAdapter:
    """Cria um adapter preparado para o diretório temporário."""
    sandbox = FilesystemSandbox(root=tmp_path)
    sandbox.ensure_ready()
    return PathlibFileSystemAdapter(sandbox)


def test_lists_files_and_directories(tmp_path: StdlibPath) -> None:
    """Lista conteúdo real com metadados corretos."""
    (tmp_path / "a.txt").write_text("abc", encoding="utf-8")
    (tmp_path / "sub").mkdir()

    directory: Directory = adapter(tmp_path).list_dir(Path("."))

    names: dict[str, FileEntry] = {entry.name: entry for entry in directory.entries}
    assert set(names) == {"a.txt", "sub"}
    assert names["a.txt"].size_bytes == 3
    assert names["a.txt"].is_dir is False
    assert names["sub"].is_dir is True


def test_empty_directory(tmp_path: StdlibPath) -> None:
    """Diretório vazio retorna tupla vazia."""
    assert not adapter(tmp_path).list_dir(Path(".")).entries


def test_missing_entry(tmp_path: StdlibPath) -> None:
    """Entrada inexistente levanta FileNotFound."""
    with pytest.raises(expected_exception=FileNotFound):
        adapter(tmp_path).stat(Path("missing"))


def test_file_instead_of_directory(tmp_path: StdlibPath) -> None:
    """Arquivo usado como diretório levanta NotADirectory."""
    (tmp_path / "a.txt").write_text("x", encoding="utf-8")

    with pytest.raises(expected_exception=NotADirectory):
        adapter(tmp_path).list_dir(Path("a.txt"))


def test_symlink_outside_is_rejected_and_hidden(tmp_path: StdlibPath) -> None:
    """Symlink externo falha em stat e não aparece em list_dir."""
    outside: StdlibPath = tmp_path.parent / "outside.txt"
    outside.write_text("outside", encoding="utf-8")
    (tmp_path / "outside-link").symlink_to(outside)
    fs: PathlibFileSystemAdapter = adapter(tmp_path)

    with pytest.raises(expected_exception=SymlinkEscape):
        fs.stat(Path("outside-link"))

    assert all(entry.name != "outside-link" for entry in fs.list_dir(Path(".")).entries)


def test_symlink_inside_works(tmp_path: StdlibPath) -> None:
    """Symlink para dentro do root preserva is_symlink."""
    (tmp_path / "a.txt").write_text("x", encoding="utf-8")
    (tmp_path / "inside-link").symlink_to(tmp_path / "a.txt")
    fs: PathlibFileSystemAdapter = adapter(tmp_path)

    entry: FileEntry = fs.stat(Path("inside-link"))

    assert entry.is_symlink is True
    assert any(
        item.name == "inside-link" and item.is_symlink for item in fs.list_dir(Path(".")).entries
    )


def test_dot_lists_root(tmp_path: StdlibPath) -> None:
    """Path('.') representa a raiz e pode ser listado."""
    (tmp_path / "a.txt").write_text("x", encoding="utf-8")

    assert {entry.name for entry in adapter(tmp_path).list_dir(Path(".")).entries} == {"a.txt"}
