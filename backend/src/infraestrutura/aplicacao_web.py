"""Composição da aplicação: API e frontend no mesmo processo."""

import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.responses import Response
from starlette.types import Scope

from src.adaptadores.api import criar_rotas
from src.aplicacao.buscar_arquivos import BuscarArquivos
from src.infraestrutura.localizador import LocalizadorLocal

PASTA_FRONTEND: Path = Path(__file__).resolve().parents[3] / "frontend"
NOMES_PERMITIDOS: list[str] = ["127.0.0.1", "localhost"]


class ArquivosDaTela(StaticFiles):
    """Arquivos da tela que o navegador sempre confere antes de reutilizar."""

    async def get_response(self, path: str, scope: Scope) -> Response:
        """Acrescenta o cabeçalho de cache à resposta."""
        resposta: Response = await super().get_response(path, scope)
        resposta.headers["Cache-Control"] = "no-cache"
        return resposta


def criar_aplicacao() -> FastAPI:
    """Monta as dependências e devolve a aplicação."""
    raiz: Path = Path(os.environ.get("PASTA_RAIZ", ".")).expanduser().resolve()
    if not raiz.is_dir():
        raise NotADirectoryError(f"PASTA_RAIZ não é uma pasta: {raiz}")
    aplicacao = FastAPI(title="Gerenciador de Favoritos")
    aplicacao.add_middleware(TrustedHostMiddleware, allowed_hosts=NOMES_PERMITIDOS)
    aplicacao.include_router(criar_rotas(BuscarArquivos(LocalizadorLocal(raiz))))
    aplicacao.mount("/", ArquivosDaTela(directory=PASTA_FRONTEND, html=True))
    return aplicacao
