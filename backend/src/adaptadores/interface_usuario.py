# pylint: disable=line-too-long

"""Páginas NiceGUI que chamam casos de uso diretamente por DI."""

from nicegui import ui
from nicegui.elements.column import Column
from nicegui.elements.input import Input
from nicegui.elements.select import Select
from nicegui.elements.table import Table
from nicegui.elements.upload import Upload
from nicegui.events import GenericEventArguments, UploadEventArguments

from src.aplicacao.listar_diretorios import ListarDiretorios, ResultadoListagemDiretorio
from src.aplicacao.operacoes_favoritos import (
    ArquivoFavoritoInvalido,
    ArquivoFavoritoMuitoGrande,
    AtualizarFavorito,
    FavoritoNaoEncontrado,
    ImportarFavoritos,
    ListarFavoritos,
    ObterFavorito,
    RemoverFavorito,
    ResultadoImportacao,
    ResultadoListagemFavoritos,
    UrlJaExiste,
)
from src.dominio.modelo_favoritos import Favorito, FiltrosFavorito

_OPCOES_ORDENACAO: dict[str, str] = {
    "data_desc": "Mais recente",
    "data_asc": "Mais antigo",
    "titulo_asc": "Título (A-Z)",
    "titulo_desc": "Título (Z-A)",
    "url_asc": "URL (A-Z)",
    "url_desc": "URL (Z-A)",
    "pasta_asc": "Pasta (A-Z)",
    "pasta_desc": "Pasta (Z-A)",
}


def renderizar_cabecalho(titulo: str) -> None:
    """Renderiza o cabeçalho da página com título e estilo."""
    with ui.header(elevated=True).classes("items-center"):
        ui.label(titulo).classes("text-lg font-semibold")


# --------------------------------------------------------------------------- #
# Explorador
# --------------------------------------------------------------------------- #
def registrar_pagina_explorador(caso_uso: ListarDiretorios) -> None:
    """Registra a página de explorador de arquivos."""

    @ui.page(path="/explorer")
    def pagina_explorador() -> None:
        """Renderiza a página de explorador de arquivos."""
        renderizar_cabecalho(titulo="Explorador de arquivos")
        campo_caminho: Input = ui.input(label="Diretório", value=".")
        tabela: Table = ui.table(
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
            """Carrega o diretório e atualiza a tabela."""
            listagem: ResultadoListagemDiretorio = caso_uso.listar_diretorio(
                caminho_relativo=campo_caminho.value or "."
            )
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


# --------------------------------------------------------------------------- #
# Importação
# --------------------------------------------------------------------------- #
def registrar_pagina_importacao(
    caso_uso: ImportarFavoritos,
    tamanho_maximo_upload: int,
) -> None:
    """Registra a página de importação de favoritos."""

    @ui.page(path="/favoritos/import")
    def pagina_importacao() -> None:
        renderizar_cabecalho(titulo="Importar favoritos")
        resultado: Column = ui.column()

        async def tratar_upload(
            evento: UploadEventArguments,
        ) -> None:
            try:
                importado: ResultadoImportacao = caso_uso.importar_html(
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
                ui.label(f"{importado.novos} novo(s), {importado.mesclados} mesclado(s)")

        envio: Upload = ui.upload(
            max_file_size=tamanho_maximo_upload,
            on_rejected=lambda: ui.notify(
                "Arquivo maior que o limite permitido",
                type="negative",
            ),
            label="Arquivo HTML de favoritos",
            on_upload=tratar_upload,
        )
        envio.props('accept=".html,.htm"')


# --------------------------------------------------------------------------- #
# Lista de favoritos
# --------------------------------------------------------------------------- #
def registrar_pagina_lista_favoritos(
    listar: ListarFavoritos,
    remover: RemoverFavorito,
) -> None:
    """Registra a página de listagem de favoritos."""

    @ui.page(path="/favoritos")
    def pagina_lista() -> None:
        renderizar_cabecalho(titulo="Favoritos")

        campo_busca: Input = ui.input(label="Buscar").classes("w-96")
        dropdown_ordenacao: Select = ui.select(
            options=_OPCOES_ORDENACAO,
            value="data_desc",
            label="Ordenar",
        ).classes("w-48")

        tabela: Table = ui.table(
            columns=[
                {
                    "name": "titulo",
                    "label": "Título",
                    "field": "titulo",
                    "align": "left",
                },
                {
                    "name": "url",
                    "label": "URL",
                    "field": "url",
                    "align": "left",
                },
                {
                    "name": "pasta",
                    "label": "Pasta",
                    "field": "pasta",
                    "align": "left",
                },
                {
                    "name": "etiquetas",
                    "label": "Etiquetas",
                    "field": "etiquetas",
                    "align": "left",
                },
                {
                    "name": "acoes",
                    "label": "Ações",
                    "field": "acoes",
                    "align": "right",
                },
            ],
            rows=[],
            row_key="id_favorito",
        )

        def carregar() -> None:
            filtros = FiltrosFavorito(
                texto=campo_busca.value or None,
                ordenacao=dropdown_ordenacao.value or "data_desc",
            )
            resultado: ResultadoListagemFavoritos = listar.listar(filtros)
            tabela.rows = [
                {
                    "id_favorito": f.id_favorito,
                    "titulo": f.titulo,
                    "url": f.url,
                    "pasta": "/".join(f.caminho_da_pasta),
                    "etiquetas": ", ".join(f.etiquetas),
                }
                for f in resultado.itens
            ]
            ui.notify(
                f"{resultado.total} favorito(s)",
                type="info",
            )

        def remover_linha(id_favorito: int) -> None:
            remover.remover(id_favorito)
            ui.notify(
                f"Favorito #{id_favorito} removido",
                type="positive",
            )
            carregar()

        def ao_remover(evento: GenericEventArguments) -> None:
            valor = evento.args
            if isinstance(valor, list):
                valor = valor[0]
            remover_linha(int(valor))

        tabela.add_slot(
            "body-cell-acoes",
            r"""
            <q-td :props="props">
                <q-btn flat dense icon="edit"
                       :href="`/favoritos/${props.row.id_favorito}`" />
                <q-btn flat dense icon="delete"
                       @click="() => $parent.$emit('remover', props.row.id_favorito)" />
            </q-td>
            """,
        )
        tabela.on("remover", ao_remover)

        ui.button("Buscar", on_click=carregar)
        carregar()


# --------------------------------------------------------------------------- #
# Detalhe / edição
# --------------------------------------------------------------------------- #
def registrar_pagina_detalhe_favorito(
    obter: ObterFavorito,
    atualizar: AtualizarFavorito,
    remover: RemoverFavorito,
) -> None:
    """Registra a página de detalhe/edição de favorito."""

    @ui.page(path="/favoritos/{id_favorito}")
    def pagina_detalhe(id_favorito: str) -> None:
        try:
            id_int = int(id_favorito)
        except ValueError:
            renderizar_cabecalho(titulo="Favorito")
            ui.label("ID inválido").classes("text-negative")
            return

        favorito: Favorito | None = obter.obter(id_favorito=id_int)
        if favorito is None:
            renderizar_cabecalho(titulo="Favorito")
            ui.label(f"Favorito #{id_int} não encontrado").classes("text-negative")
            ui.button(
                "Voltar",
                on_click=lambda: ui.navigate.to("/favoritos"),
            )
            return

        renderizar_cabecalho(titulo=f"Favorito #{id_int}")

        campo_titulo: Input = ui.input(label="Título", value=favorito.titulo).classes("w-full")
        campo_url: Input = ui.input(label="URL", value=favorito.url).classes("w-full")
        campo_pasta: Input = ui.input(
            label="Pasta (a/b/c)",
            value="/".join(favorito.caminho_da_pasta),
        ).classes("w-full")
        campo_etiquetas = ui.input(
            label="Etiquetas (separadas por vírgula)",
            value=", ".join(favorito.etiquetas),
        ).classes("w-full")

        if favorito.icone is not None:
            ui.image(f"/api/bookmarks/{id_int}/icone").classes("w-16 h-16")

        ui.label(f"Adicionado em: {favorito.data_adicao or '—'}")
        ui.label(f"Modificado em: {favorito.modificado_em or '—'}")

        def salvar() -> None:
            etiquetas_texto: str = campo_etiquetas.value or ""
            etiquetas: tuple[str, ...] = tuple(t.strip() for t in etiquetas_texto.split(",") if t.strip())
            pasta_texto: str = campo_pasta.value or ""
            caminho: tuple[str, ...] = tuple(p for p in pasta_texto.split("/") if p)
            try:
                atualizar.atualizar(
                    id_favorito=id_int,
                    titulo=campo_titulo.value,
                    url=campo_url.value or None,
                    etiquetas=etiquetas,
                    caminho_da_pasta=caminho,
                )
                ui.notify("Salvo", type="positive")
            except (FavoritoNaoEncontrado, UrlJaExiste) as erro:
                ui.notify(str(erro), type="negative")

        with ui.row():
            ui.button("Salvar", on_click=salvar)
            ui.button(
                "Voltar",
                on_click=lambda: ui.navigate.to("/favoritos"),
            ).props("flat")

        def abrir_confirmacao() -> None:
            with ui.dialog() as dialogo, ui.card():
                ui.label(f"Remover favorito #{id_int}?")
                with ui.row():

                    def confirmar() -> None:
                        remover.remover(id_favorito=id_int)
                        dialogo.close()
                        ui.navigate.to("/favoritos")

                    ui.button("Cancelar", on_click=dialogo.close)
                    ui.button("Remover", on_click=confirmar).classes("bg-negative text-white")
            dialogo.open()

        ui.button("Remover", on_click=abrir_confirmacao).classes("bg-negative text-white")
