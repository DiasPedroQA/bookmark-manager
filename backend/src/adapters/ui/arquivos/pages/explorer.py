"""backend/src/adapters/ui/arquivos/pages/explorer.py.

Página do explorador que chama o use case diretamente por DI.
"""

from nicegui import ui
from nicegui.elements.input import Input
from nicegui.elements.table import Table

from src.adapters.ui.shared.layout import render_page_header
from src.application.arquivos.dtos.directory_listing_dto import DirectoryListingDTO
from src.application.arquivos.use_cases.list_directory import ListDirectoryUseCase


def register_explorer_page(use_case: ListDirectoryUseCase) -> None:
    """Registra a página `/explorer` para a instância fornecida."""

    @ui.page("/explorer")
    def explorer_page() -> None:
        render_page_header("Explorador de arquivos")

        path_input: Input = ui.input(label="Diretório", value=".")
        table: Table = ui.table(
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
            listing: DirectoryListingDTO = use_case.execute(path_input.value or ".")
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
