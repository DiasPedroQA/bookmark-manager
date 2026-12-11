"""Testes dos endpoints de saúde da aplicação."""

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient, Response


@pytest.mark.asyncio
async def test_healthz(app_api_only: FastAPI) -> None:
    """O health check responde com estado saudável."""
    transport = ASGITransport(app=app_api_only)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response: Response = await client.get(url="/healthz")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_readyz_reflects_ui_setting(app_api_only: FastAPI) -> None:
    """O ready check expõe o modo de interface efetivamente configurado."""
    transport = ASGITransport(app=app_api_only)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response: Response = await client.get(url="/readyz")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["ui_enabled"] is False
