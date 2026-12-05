# backend/main.py

"""
Arquivo principal do backend da aplicação.
"""

from fastapi import FastAPI

app = FastAPI(
    title="Bookmark Manager",
    version="0.1.0"
)


@app.get(path="/")
def root() -> dict[str, str]:
    """
    Rota de teste da aplicação.
    """

    return {
        "application": "Bookmark Manager",
        "backend": "FastAPI",
        "status": "UP",
    }


@app.get(path="/health")
def health() -> dict[str, str]:
    """
    Verifica a saúde da aplicação.
    """

    return {
        "status": "UP"
    }
