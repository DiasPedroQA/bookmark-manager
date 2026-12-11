"""Testes puros do value object Path."""

from dataclasses import FrozenInstanceError

import pytest

from src.domain.arquivos.exceptions.file_errors import InvalidPath, PathTraversal
from src.domain.arquivos.value_objects.path import Path


@pytest.mark.parametrize(
    argnames=("raw", "normalized"),
    argvalues=[
        (".", "."),
        ("a", "a"),
        ("a/b", "a/b"),
        ("a/b/c.txt", "a/b/c.txt"),
        ("pasta com espaço", "pasta com espaço"),
        ("ação.txt", "ação.txt"),
        ("./a//b/", "a/b"),
    ],
)
def test_valid_paths(raw: str, normalized: str) -> None:
    """Caminhos válidos são normalizados."""
    assert Path(raw).raw == normalized


@pytest.mark.parametrize(
    argnames="raw",
    argvalues=["", "/etc/passwd", "C:/x", "a\\b", "a/../b", "../a", "a\x00b"],
)
def test_invalid_paths(raw: str) -> None:
    """Caminhos perigosos ou malformados são rejeitados."""
    with pytest.raises(expected_exception=(InvalidPath, PathTraversal)):
        Path(raw)


def test_join_and_parent() -> None:
    """Join cria componentes e parent percorre até a raiz."""
    path: Path = Path("a").join("b")

    assert path.raw == "a/b"
    assert path.parent == Path("a")
    parent: Path | None = path.parent
    assert parent is not None
    assert parent.parent == Path(".")
    assert Path("a").parent == Path(".")
    assert Path(".").parent is None


def test_join_rejects_nested_segments() -> None:
    """Join aceita somente um segmento simples."""
    with pytest.raises(expected_exception=InvalidPath):
        Path("a").join("b/c")


def test_resolve_within() -> None:
    """Resolve limita o resultado lexical ao root informado."""
    assert Path("a/b").resolve_within("/root") == "/root/a/b"
    assert Path(".").resolve_within("/root") == "/root"


def test_path_is_immutable_and_hashable() -> None:
    """Path é congelado e possui igualdade/hash coerentes."""
    path = Path("a/b")

    with pytest.raises(expected_exception=FrozenInstanceError):
        path.raw = "x"  # type: ignore[misc]

    assert path == Path("a/b")
    assert path != Path("a/c")
    assert len({path, Path("a/b")}) == 1
