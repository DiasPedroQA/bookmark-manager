"""Testes HTTP consolidados da aplicação."""

from fastapi import FastAPI
from fastapi.testclient import TestClient


def test_saude_pronto_e_openapi(iniciar_backend: FastAPI) -> None:
    """Endpoints de saúde e contrato OpenAPI estão disponíveis."""
    cliente = TestClient(iniciar_backend)
    assert cliente.get("/backend_ok").json() == {"status": "ok"}
    assert cliente.get("/frontend_ok").json()["ui_enabled"] is False
    caminhos = iniciar_backend.openapi()["paths"]
    assert "/api/v1/arquivos" in caminhos
    assert "/api/bookmarks/import" in caminhos
    assert "/api/bookmarks/export" in caminhos


def test_importacao_e_exportacao(iniciar_backend: FastAPI) -> None:
    """Importação e exportação preservam o contrato público."""
    cliente = TestClient(iniciar_backend)
    html = b"<DL><H3>Tech</H3><DL><A HREF='https://x.example'>X</A></DL></DL>"
    resposta_importacao = cliente.post(
        "/api/bookmarks/import",
        files={"file": ("favoritos.html", html, "text/html")},
    )
    assert resposta_importacao.status_code == 200
    assert resposta_importacao.json()["bookmarks"][0]["caminho_da_pasta"] == ["Tech"]

    resposta_exportacao = cliente.post(
        "/api/bookmarks/export",
        json={
            "format": "json",
            "bookmarks": [
                {
                    "titulo": "X",
                    "url": "https://x.example",
                    "caminho_da_pasta": ["Tech"],
                }
            ],
        },
    )
    assert resposta_exportacao.status_code == 200
    itens_json = [
        objeto
        for objeto in _objetos_json(resposta_exportacao.json())
        if objeto.get("url") == "https://x.example"
    ]
    assert len(itens_json) == 1


def test_formato_exportacao_invalido(iniciar_backend: FastAPI) -> None:
    """Formato desconhecido e arquivo ausente têm status claros."""
    cliente = TestClient(iniciar_backend)
    exportacao = cliente.post(
        "/api/bookmarks/export",
        json={"format": "xml", "bookmarks": []},
    )
    arquivo_ausente = cliente.get(
        "/api/v1/arquivos",
        params={"path": "missing"},
    )
    assert exportacao.status_code == 400
    assert arquivo_ausente.status_code == 404


def test_modos_interface(
    iniciar_backend: FastAPI,
    iniciar_frontend: FastAPI,
) -> None:
    """UI é montada somente quando habilitada."""
    assert TestClient(iniciar_backend).get("/backend_ok").status_code == 200
    cliente = TestClient(iniciar_frontend)
    assert cliente.get("/explorer").status_code == 200
    assert cliente.get("/favoritos/import").status_code == 200


def _objetos_json(no: object) -> list[dict[str, object]]:
    """Coleta todos os objetos JSON (dicts), em qualquer nível de aninhamento."""
    if isinstance(no, dict):
        return [no, *(objeto for valor in no.values() for objeto in _objetos_json(valor))]
    if isinstance(no, list):
        return [objeto for item in no for objeto in _objetos_json(item)]
    return []
