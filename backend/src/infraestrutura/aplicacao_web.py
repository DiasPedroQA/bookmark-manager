"""Composição da aplicação: API e frontend no mesmo processo."""

import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from src.adaptadores.api import criar_rotas
from src.aplicacao.buscar_arquivos import BuscarArquivos
from src.infraestrutura.localizador import LocalizadorLocal

PASTA_FRONTEND: Path = Path(__file__).resolve().parents[3] / "frontend"


def criar_aplicacao() -> FastAPI:
    """Monta as dependências e devolve a aplicação."""
    raiz: Path = Path(os.environ.get("PASTA_RAIZ", ".")).expanduser().resolve()
    if not raiz.is_dir():
        raise NotADirectoryError(f"PASTA_RAIZ não é uma pasta: {raiz}")
    aplicacao = FastAPI(title="Gerenciador de Favoritos")
    aplicacao.include_router(criar_rotas(BuscarArquivos(LocalizadorLocal(raiz))))
    aplicacao.mount("/", StaticFiles(directory=PASTA_FRONTEND, html=True))
    return aplicacao
