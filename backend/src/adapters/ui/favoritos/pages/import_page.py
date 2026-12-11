"""backend/src/adapters/ui/favoritos/pages/import_page.py.

Página de importação que chama o use case diretamente por DI.
"""

from nicegui import ui
from nicegui.events import UploadEventArguments

from src.adapters.ui.shared.layout import render_page_header
from src.application.favoritos.use_cases.import_bookmarks import (
    BookmarkFileTooLarge,
    ImportBookmarksUseCase,
    InvalidBookmarkFile,
)


def register_import_page(use_case: ImportBookmarksUseCase, max_upload_bytes: int) -> None:
    """Registra a página `/favoritos/import` para a instância fornecida."""

    @ui.page("/favoritos/import")
    def import_page() -> None:
        render_page_header("Importar favoritos")
        result = ui.column()

        async def handle_upload(event: UploadEventArguments) -> None:
            content = await event.file.read()
            filename = event.file.name
            try:
                imported = use_case.execute(
                    filename=filename,
                    content=content,
                    max_upload_bytes=max_upload_bytes,
                )
            except (InvalidBookmarkFile, BookmarkFileTooLarge) as error:
                result.clear()
                with result:
                    ui.label(str(error)).classes("text-negative")
                return

            result.clear()
            with result:
                ui.label(f"{len(imported.bookmarks)} favorito(s) importado(s)")

        upload = ui.upload(
            label="Arquivo HTML de favoritos",
            on_upload=handle_upload,
        )
        upload.props('accept=".html,.htm"')
