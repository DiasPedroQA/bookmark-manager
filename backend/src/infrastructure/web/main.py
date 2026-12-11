"""Entrypoint Uvicorn da aplicação."""

import uvicorn
from fastapi import FastAPI

from src.infrastructure.config.settings import Settings
from src.infrastructure.web.app_factory import create_app

settings = Settings()
app: FastAPI = create_app(settings)


if __name__ == "__main__":
    uvicorn.run(
        app="src.infrastructure.web.app_factory:create_app",
        factory=True,
        host="127.0.0.1",
        port=8080,
    )
