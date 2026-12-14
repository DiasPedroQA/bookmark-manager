"""Fixtures compartilhadas dos testes do backend."""

from pathlib import Path

import pytest
from fastapi import FastAPI

from src.infraestrutura.aplicacao_web import iniciar_aplicacao
from src.infraestrutura.configuracoes import ConfiguracoesAplicacao


@pytest.fixture
def iniciar_backend() -> FastAPI:
    """Cria a aplicação no modo API-only."""
    return iniciar_aplicacao(
        configuracoes=ConfiguracoesAplicacao(
            raiz_sistema_arquivos=Path("./data"),
            interface_usuario_ativada=False,
        )
    )


@pytest.fixture
def iniciar_frontend() -> FastAPI:
    """Cria a aplicação com interface habilitada."""
    return iniciar_aplicacao(
        configuracoes=ConfiguracoesAplicacao(
            raiz_sistema_arquivos=Path("./data"),
            interface_usuario_ativada=True,
        )
    )
