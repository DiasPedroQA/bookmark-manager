"""backend/src/adapters/ui/shared/layout.py.

Layout visual compartilhado para as páginas NiceGUI.
"""

from nicegui import ui


def render_page_header(title: str) -> None:
    """Renderiza o cabeçalho padrão das páginas da aplicação."""
    with ui.header(elevated=True).classes("items-center"):
        ui.label(title).classes("text-lg font-semibold")
