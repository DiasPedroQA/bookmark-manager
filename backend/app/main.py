"""Ponto de entrada da aplicação FastAPI."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app import config
from backend.app.api import bookmarks, filesystem, health

app = FastAPI(
    title="Bookmark Manager",
    version="0.1.0",
)

app.add_middleware(
    middleware_class=CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router=health.router)
app.include_router(router=filesystem.router)
app.include_router(router=bookmarks.router)
