"""Ponto de entrada do servidor FastAPI."""

import os

import uvicorn

from src.infraestrutura.registros import configurar_registros


def main() -> None:
    """Inicia o servidor local."""
    configurar_registros(nivel="INFO")
    uvicorn.run(
        app="src.infraestrutura.aplicacao_web:iniciar_aplicacao",
        factory=True,
        host=os.environ.get("BOOKMARK_HOST", "127.0.0.1"),
        port=8080,
    )


if __name__ == "__main__":
    main()
