"""Endpoints públicos de saúde e prontidão."""

from fastapi import APIRouter, Request

router = APIRouter(tags=["saúde"])


@router.get("/healthz")
def healthz() -> dict[str, str]:
    """Informa que o processo responde a requisições."""
    return {"status": "ok"}


@router.get("/readyz")
def readyz(request: Request) -> dict[str, str | bool]:
    """Informa o estado de prontidão e o modo de interface."""
    ui_enabled = bool(request.app.state.settings.ui_enabled)
    return {"status": "ok", "ui_enabled": ui_enabled}
