"""Ponto de entrada da aplicação FastAPI."""

from fastapi import FastAPI

from backend.app.api import bookmarks, filesystem, health

app = FastAPI(
    title="Bookmark Manager",
    version="0.1.0",
)

app.include_router(router=health.router)
app.include_router(router=filesystem.router)
app.include_router(router=bookmarks.router)


@app.get(path="/")
def root() -> dict[str, str]:
    """Rota de teste da aplicação."""
    return {
        "application": "Bookmark Manager",
        "backend": "FastAPI",
        "status": "UP",
    }
