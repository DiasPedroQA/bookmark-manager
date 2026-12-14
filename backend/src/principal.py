"""Ponto de entrada do servidor FastAPI."""

import uvicorn

from src.infraestrutura.registros import configurar_registros


def main() -> None:
    """Inicia o servidor local."""
    configurar_registros("INFO")
    uvicorn.run(
        app="src.infraestrutura.aplicacao_web:iniciar_aplicacao",
        factory=True,
        host="0.0.0.0",
        port=8080,
    )


if __name__ == "__main__":
    main()
