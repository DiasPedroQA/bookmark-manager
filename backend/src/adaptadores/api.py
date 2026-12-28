"""Rotas HTTP."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, UploadFile

from src.aplicacao.buscar_arquivos import BuscarArquivos
from src.aplicacao.importar_favoritos import (
    TAMANHO_MAXIMO_EM_BYTES,
    ArquivoInvalido,
    ArquivoMuitoGrande,
    importar_favoritos,
)
from src.dominio.busca import CriterioDeBusca
from src.dominio.favorito import Favorito


def criar_rotas(buscar_arquivos: BuscarArquivos) -> APIRouter:
    """Cria as rotas ligadas ao caso de uso."""
    rotas = APIRouter(prefix="/api")

    @rotas.get("/busca")
    def buscar(
        extensao: str = ".html",
        termo: Annotated[list[str] | None, Query()] = None,
        profundidade: Annotated[int, Query(ge=0, le=50)] = 10,
    ) -> list[str]:
        termos: tuple[str, ...] = tuple(termo or ())
        return buscar_arquivos.executar(CriterioDeBusca(extensao, termos, profundidade))

    @rotas.post("/importar")
    def importar(arquivo: UploadFile) -> list[Favorito]:
        conteudo: bytes = arquivo.file.read(TAMANHO_MAXIMO_EM_BYTES + 1)
        try:
            return importar_favoritos(arquivo.filename or "", conteudo)
        except ArquivoInvalido as erro:
            raise HTTPException(status_code=400, detail=str(erro)) from erro
        except ArquivoMuitoGrande as erro:
            raise HTTPException(status_code=413, detail=str(erro)) from erro

    return rotas
