"""Factory única da aplicação FastAPI e NiceGUI."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from nicegui import ui

from src.adaptadores.api import (
    registrar_tratadores_erros,
    router_arquivos,
    router_favoritos,
    router_saude,
)
from src.adaptadores.interface_usuario import (
    registrar_pagina_detalhe_favorito,
    registrar_pagina_explorador,
    registrar_pagina_importacao,
    registrar_pagina_lista_favoritos,
)
from src.infraestrutura.composicao import obter_dependencias
from src.infraestrutura.configuracoes import (
    ConfiguracoesAplicacao,
    obter_configuracoes,
)
from src.infraestrutura.registros import configurar_registros

PREFIXO_FAVORITOS = "/api/bookmarks"


def iniciar_aplicacao(
    configuracoes: ConfiguracoesAplicacao | None = None,
) -> FastAPI:
    """Cria a aplicação API-only ou API mais interface."""
    configuracoes_resolvidas: ConfiguracoesAplicacao = configuracoes or obter_configuracoes()
    configurar_registros(configuracoes_resolvidas.nivel_logs)

    aplicacao = FastAPI(
        title="bookmark-manager",
        docs_url="/docs",
        openapi_url=(f"{configuracoes_resolvidas.prefixo_api}/openapi.json"),
    )
    aplicacao.state.configuracoes = configuracoes_resolvidas
    dependencias = obter_dependencias(configuracoes=configuracoes_resolvidas)
    aplicacao.state.dependencias = dependencias

    aplicacao.add_middleware(
        middleware_class=CORSMiddleware,
        allow_origins=list(configuracoes_resolvidas.origens_cors),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    aplicacao.include_router(router_saude)
    aplicacao.include_router(
        router_arquivos,
        prefix=configuracoes_resolvidas.prefixo_api,
    )
    aplicacao.include_router(
        router_favoritos,
        prefix=PREFIXO_FAVORITOS,
    )
    registrar_tratadores_erros(aplicacao)

    if configuracoes_resolvidas.interface_usuario_ativada:
        registrar_pagina_explorador(
            caso_uso=dependencias.listar_diretorios,
        )
        registrar_pagina_importacao(
            caso_uso=dependencias.importar_favoritos,
            tamanho_maximo_upload=(configuracoes_resolvidas.tamanho_maximo_upload),
        )
        registrar_pagina_lista_favoritos(
            listar=dependencias.listar_favoritos,
            remover=dependencias.remover_favorito,
        )
        registrar_pagina_detalhe_favorito(
            obter=dependencias.obter_favorito,
            atualizar=dependencias.atualizar_favorito,
            remover=dependencias.remover_favorito,
        )
        ui.run_with(app=aplicacao)

    return aplicacao
