"""Factory única para os modos API-only e UI + API."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from nicegui import ui

from src.adapters.api.arquivos.router import router as arquivos_router
from src.adapters.api.errors import register_error_handlers
from src.adapters.api.favoritos.router import router as favoritos_router
from src.adapters.api.saude import router as saude_router
from src.adapters.ui.arquivos.pages.explorer import register_explorer_page
from src.adapters.ui.favoritos.pages.import_page import register_import_page
from src.application.favoritos.use_cases.import_bookmarks import ImportBookmarksUseCase
from src.infrastructure.config.settings import Settings, get_settings
from src.infrastructure.di.container import get_container
from src.infrastructure.logging import configure_logging


def create_app(settings: Settings | None = None) -> FastAPI:
    """Cria a aplicação e monta a UI somente quando habilitada."""
    resolved_settings: Settings = settings or get_settings()
    configure_logging(resolved_settings.log_level)

    app = FastAPI(
        title="bookmark-manager",
        docs_url="/docs",
        openapi_url=f"{resolved_settings.api_prefix}/openapi.json",
    )
    app.state.settings = resolved_settings
    app.state.container = get_container(resolved_settings)
    app.add_middleware(
        middleware_class=CORSMiddleware,
        allow_origins=list(resolved_settings.cors_origins),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(router=saude_router)
    app.include_router(router=arquivos_router, prefix=resolved_settings.api_prefix)
    app.include_router(
        router=favoritos_router,
        prefix="/api",
    )
    register_error_handlers(app)

    if resolved_settings.ui_enabled:
        register_explorer_page(app.state.container.list_directory_uc)
        register_import_page(ImportBookmarksUseCase(), resolved_settings.max_upload_bytes)
        ui.run_with(app)

    return app
