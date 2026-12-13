"""Backend/src/infrastructure/web.py.

Factory única da aplicação FastAPI e NiceGUI.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from nicegui import ui

from src.adapters.api import (
    bookmarks_router,
    files_router,
    health_router,
    register_error_handlers,
)
from src.adapters.ui import register_explorer_page, register_import_page
from src.application.bookmarks import ImportBookmarks
from src.infrastructure.config import Settings, get_settings
from src.infrastructure.container import get_container
from src.infrastructure.logging import configure_logging


def create_app(settings: Settings | None = None) -> FastAPI:
    """Cria a aplicação API-only ou API mais UI."""
    resolved = settings or get_settings()
    configure_logging(resolved.log_level)
    app = FastAPI(
        title="bookmark-manager",
        docs_url="/docs",
        openapi_url=f"{resolved.api_prefix}/openapi.json",
    )
    app.state.settings = resolved
    app.state.container = get_container(resolved)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(resolved.cors_origins),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(health_router)
    app.include_router(files_router, prefix=resolved.api_prefix)
    app.include_router(bookmarks_router, prefix="/api")
    register_error_handlers(app)
    if resolved.ui_enabled:
        register_explorer_page(app.state.container.list_directory)
        register_import_page(ImportBookmarks(), resolved.max_upload_bytes)
        ui.run_with(app)
    return app
