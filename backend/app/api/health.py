"""Arquivo de rotas para health check."""

from fastapi import APIRouter

router = APIRouter()

@router.get(path="/health")
def health() -> dict[str, str]:
    """Rota de health check da aplicação."""
    return {
        "status": "UP",
        "backend": "python-fastapi"
    }
