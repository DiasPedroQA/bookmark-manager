"""Teste de contrato do OpenAPI gerado pelo FastAPI."""

from fastapi.testclient import TestClient
from httpx import Response

from backend.app.main import app

client = TestClient(app)


def test_openapi_lista_todos_os_endpoints() -> None:
    """Se um router não for registrado, o teste falha."""
    response: Response = client.get("/openapi.json")
    assert response.status_code == 200
    paths: dict = response.json()["paths"]
    assert "/health" in paths
    assert "/api/filesystem/folders" in paths
    assert "/api/filesystem/files" in paths
    assert "/api/bookmarks/import" in paths


def test_bookmark_import_e_multipart_com_resposta_200() -> None:
    """O endpoint de import expõe o contrato esperado no OpenAPI."""
    schema: dict = client.get("/openapi.json").json()
    operacao: dict = schema["paths"]["/api/bookmarks/import"]["post"]
    assert "multipart/form-data" in operacao["requestBody"]["content"]
    assert "200" in operacao["responses"]


def test_schema_de_resposta_do_import_tem_total_e_bookmarks() -> None:
    """O schema de saída deve expor `total` e `bookmarks`."""
    schema: dict = client.get("/openapi.json").json()
    resultado: dict = schema["components"]["schemas"]["ImportResultadoSchema"]
    assert "total" in resultado["properties"]
    assert "bookmarks" in resultado["properties"]
