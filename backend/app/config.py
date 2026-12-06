"""Configurações da aplicação, lidas do ambiente."""

import os

APP_NAME: str = os.getenv("APP_NAME", "Bookmark Manager")
APP_ENV: str = os.getenv("APP_ENV", "dev")
DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./bookmarks.db")

CORS_ORIGINS: list[str] = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]

MAX_UPLOAD_BYTES: int = int(os.getenv("MAX_UPLOAD_BYTES", str(10 * 1024 * 1024)))
