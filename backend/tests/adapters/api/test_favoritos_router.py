"""Testes HTTP da importação de favoritos."""

from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx import Response

from src.infrastructure.config.settings import Settings
from src.infrastructure.web.app_factory import create_app


def test_import_returns_existing_contract() -> None:
    """O endpoint novo preserva campos e caminho da API atual."""
    app: FastAPI = create_app(Settings(filesystem_root=Path("./test-data"), ui_enabled=False))
    html = b"<DL><p><DT><H3>Tech</H3><DL><p><DT><A HREF='https://x.example'>X</A></DL><p></DL><p>"

    response: Response = TestClient(app).post(
        "/api/bookmarks/import",
        files={"file": ("favoritos.html", html, "text/html")},
    )

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["bookmarks"][0] == {
        "titulo": "X",
        "url": "https://x.example",
        "add_date": None,
        "caminho_da_pasta": ["Tech"],
    }


@pytest.mark.parametrize(
    argnames=("filename", "content", "status"),
    argvalues=[
        ("favoritos.txt", b"x", 400),
        ("favoritos.html", b"", 400),
        ("favoritos.html", b"\xff\xfe", 400),
        ("favoritos.html", b"123456", 413),
    ],
)
def test_import_rejects_invalid_files(
    filename: str,
    content: bytes,
    status: int,
) -> None:
    """Erros de domínio são expostos pelos códigos HTTP existentes."""
    app: FastAPI = create_app(
        settings=Settings(
            filesystem_root=Path("./test-data"),
            ui_enabled=False,
            max_upload_bytes=5,
        )
    )
    response: Response = TestClient(app).post(
        "/api/bookmarks/import",
        files={"file": (filename, content, "text/html")},
    )

    assert response.status_code == status
