"""backend/tests/adapters/api/test_arquivos_router.py.

Testes HTTP da fatia list_directory.
"""

from pathlib import Path

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient, Response

from src.adapters.api.dependencies import get_list_directory_uc
from src.application.arquivos.use_cases.list_directory import ListDirectoryUseCase
from src.infrastructure.config.settings import Settings
from src.infrastructure.web.app_factory import create_app

from ...application.arquivos.fakes.in_memory_file_system import InMemoryFileSystem


@pytest.mark.asyncio
async def test_list_root_and_subdirectory() -> None:
    """Endpoints root e sub retornam listagens."""
    fs = InMemoryFileSystem()
    fs.add_dir("sub")
    fs.add_file("sub/a.txt", 4)
    fs.add_file("root.txt", 2)
    app: FastAPI = create_app(Settings(filesystem_root=Path("./test-data"), ui_enabled=False))
    app.dependency_overrides[get_list_directory_uc] = lambda: ListDirectoryUseCase(fs)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        root: Response = await client.get("/api/v1/arquivos")
        sub: Response = await client.get("/api/v1/arquivos", params={"path": "sub"})

    assert root.status_code == 200
    assert root.json()["total"] == 2
    assert sub.status_code == 200
    assert sub.json()["entries"][0]["name"] == "a.txt"


@pytest.mark.asyncio
async def test_list_missing_and_traversal() -> None:
    """Ausência e traversal recebem respostas HTTP específicas."""
    fs = InMemoryFileSystem()
    app: FastAPI = create_app(Settings(filesystem_root=Path("./test-data"), ui_enabled=False))
    app.dependency_overrides[get_list_directory_uc] = lambda: ListDirectoryUseCase(fs)
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        missing: Response = await client.get("/api/v1/arquivos", params={"path": "missing"})
        traversal: Response = await client.get("/api/v1/arquivos", params={"path": "../etc"})

    assert missing.status_code == 404
    assert missing.json()["error"] == "not_found"
    assert traversal.status_code == 400
    assert "traceback" not in traversal.text.lower()
    assert "path_traversal" in traversal.json()["error"]


@pytest.mark.asyncio
async def test_file_path_is_not_directory() -> None:
    """Arquivo informado como diretório retorna 400."""
    fs = InMemoryFileSystem()
    fs.add_file("arquivo.txt")
    app: FastAPI = create_app(Settings(filesystem_root=Path("./test-data"), ui_enabled=False))
    app.dependency_overrides[get_list_directory_uc] = lambda: ListDirectoryUseCase(fs)
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response: Response = await client.get(
            "/api/v1/arquivos",
            params={"path": "arquivo.txt"},
        )

    assert response.status_code == 400
    assert response.json()["error"] == "not_a_directory"
