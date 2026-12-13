"""Backend/src/adapters/ui.py.

Páginas NiceGUI opcionais que usam casos de uso diretamente por DI.
"""

from nicegui import ui
from nicegui.events import UploadEventArguments

from src.application.bookmarks import (
    BookmarkFileTooLarge,
    ImportBookmarks,
    InvalidBookmarkFile,
)
from src.application.filesystem import ListDirectory


def render_page_header(title: str) -> None:
    """Renderiza o cabeçalho padrão."""
    with ui.header(elevated=True).classes("items-center"):
        ui.label(title).classes("text-lg font-semibold")


def register_explorer_page(use_case: ListDirectory) -> None:
    """Registra `/explorer`."""

    @ui.page("/explorer")
    def explorer_page() -> None:
        render_page_header("Explorador de arquivos")
        path_input = ui.input(label="Diretório", value=".")
        table = ui.table(
            columns=[
                {"name": "name", "label": "Nome", "field": "name"},
                {"name": "relative_path", "label": "Caminho", "field": "relative_path"},
                {"name": "size_bytes", "label": "Tamanho", "field": "size_bytes"},
                {"name": "is_dir", "label": "Pasta", "field": "is_dir"},
            ],
            rows=[],
            row_key="relative_path",
        )

        def load_directory() -> None:
            listing = use_case.execute(path_input.value or ".")
            table.rows = [
                {
                    "name": entry.name,
                    "relative_path": entry.relative_path,
                    "size_bytes": entry.size_bytes,
                    "is_dir": entry.is_dir,
                }
                for entry in listing.entries
            ]

        ui.button("Listar", on_click=load_directory)
        load_directory()


def register_import_page(use_case: ImportBookmarks, max_upload_bytes: int) -> None:
    """Registra `/favoritos/import`."""

    @ui.page("/favoritos/import")
    def import_page() -> None:
        render_page_header("Importar favoritos")
        result = ui.column()

        async def handle_upload(event: UploadEventArguments) -> None:
            try:
                imported = use_case.execute(
                    filename=event.file.name,
                    content=await event.file.read(),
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

        upload = ui.upload(label="Arquivo HTML de favoritos", on_upload=handle_upload)
        upload.props('accept=".html,.htm"')
