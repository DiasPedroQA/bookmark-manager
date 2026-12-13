"""Backend/src/main.py.

Entrypoint do servidor FastAPI.
"""

import uvicorn


def run() -> None:
    """Inicia o servidor local."""
    uvicorn.run(
        "src.infrastructure.web:create_app",
        factory=True,
        host="0.0.0.0",
        port=8080,
    )


if __name__ == "__main__":
    run()
