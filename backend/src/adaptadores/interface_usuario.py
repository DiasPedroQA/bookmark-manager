"""Páginas NiceGUI que chamam casos de uso diretamente por DI."""

from nicegui import ui
from nicegui.events import UploadEventArguments

from src.aplicacao.arquivos import ListarDiretorios
from src.aplicacao.favoritos import (
    ArquivoFavoritoInvalido,
    ArquivoFavoritoMuitoGrande,
    ImportarFavoritos,
)


def renderizar_cabecalho(titulo: str) -> None:
    """Renderiza o cabeçalho padrão das páginas."""
    with ui.header(elevated=True).classes("items-center"):
        ui.label(titulo).classes("text-lg font-semibold")


def registrar_pagina_explorador(caso_uso: ListarDiretorios) -> None:
    """Registra `/explorer`."""

    @ui.page("/explorer")
    def pagina_explorador() -> None:
        renderizar_cabecalho("Explorador de arquivos")
        campo_caminho = ui.input(label="Diretório", value=".")
        tabela = ui.table(
            columns=[
                {"name": "nome", "label": "Nome", "field": "nome"},
                {
                    "name": "caminho_relativo",
                    "label": "Caminho",
                    "field": "caminho_relativo",
                },
                {
                    "name": "tamanho_bytes",
                    "label": "Tamanho",
                    "field": "tamanho_bytes",
                },
                {"name": "eh_pasta", "label": "Pasta", "field": "eh_pasta"},
            ],
            rows=[],
            row_key="caminho_relativo",
        )

        def carregar_diretorio() -> None:
            listagem = caso_uso.listar_diretorio(campo_caminho.value or ".")
            tabela.rows = [
                {
                    "nome": entrada.nome,
                    "caminho_relativo": entrada.caminho_relativo,
                    "tamanho_bytes": entrada.tamanho_bytes,
                    "eh_pasta": entrada.eh_pasta,
                }
                for entrada in listagem.itens_filhos
            ]

        ui.button("Listar", on_click=carregar_diretorio)
        carregar_diretorio()


def registrar_pagina_importacao(
    caso_uso: ImportarFavoritos,
    tamanho_maximo_upload: int,
) -> None:
    """Registra `/favoritos/import`."""

    @ui.page("/favoritos/import")
    def pagina_importacao() -> None:
        renderizar_cabecalho("Importar favoritos")
        resultado = ui.column()

        async def tratar_upload(evento: UploadEventArguments) -> None:
            try:
                importado = caso_uso.importar_html(
                    nome_arquivo=evento.file.name,
                    conteudo=await evento.file.read(),
                    tamanho_maximo_upload=tamanho_maximo_upload,
                )
            except (
                ArquivoFavoritoInvalido,
                ArquivoFavoritoMuitoGrande,
            ) as erro:
                resultado.clear()
                with resultado:
                    ui.label(str(erro)).classes("text-negative")
                return

            resultado.clear()
            with resultado:
                ui.label(f"{len(importado.favoritos)} favorito(s) importado(s)")

        envio = ui.upload(
            max_file_size=tamanho_maximo_upload,
            on_rejected=lambda: ui.notify("Arquivo maior que o limite permitido", type="negative"),
            label="Arquivo HTML de favoritos",
            on_upload=tratar_upload,
        )
        envio.props('accept=".html,.htm"')
