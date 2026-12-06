"""Configurações da aplicação, lidas do ambiente."""

import os

APP_NAME: str = os.getenv("APP_NAME", "Bookmark Manager")
APP_ENV: str = os.getenv("APP_ENV", "dev")
DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./bookmarks.db")
