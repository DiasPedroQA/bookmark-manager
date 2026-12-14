"""Schemas, dependências e routers HTTP da aplicação."""

from __future__ import annotations

from typing import cast

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request, Response, UploadFile
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict

from src.aplicacao.arquivos import (
    ListarDiretorios,
    ResultadoListagemDiretorio,
)
from src.aplicacao.favoritos import (
    ArquivoFavoritoInvalido,
    ArquivoFavoritoMuitoGrande,
    ExportarFavoritos,
    FormatoExportacaoNaoSuportado,
    ImportarFavoritos,
    ItemExportacaoFavorito,
)
from src.dominio.arquivos import (
    AcessoNegado,
    CaminhoEsperadoDiretorio,
    CaminhoInexistente,
    CaminhoInvalido,
    LinkSimbolicoForaDaRaiz,
    TentativaDeSairDaRaiz,
)


class EntradaArquivoSchema(BaseModel):
    """Entrada pública de uma listagem de diretório."""

    model_config = ConfigDict(frozen=True, from_attributes=False)

    nome: str
    caminho_relativo: str
    tamanho_bytes: int
    eh_pasta: bool
    eh_link_simbolico: bool
    data_modificacao_iso: str


class ResultadoListagemDiretorioSchema(BaseModel):
    """Resposta pública de uma listagem."""

    model_config = ConfigDict(frozen=True, from_attributes=False)

    caminho_pasta: str
    itens_filhos: list[EntradaArquivoSchema]
    total: int

    @classmethod
    def a_partir_de_resultado(
        cls,
        resultado: ResultadoListagemDiretorio,
    ) -> ResultadoListagemDiretorioSchema:
        """Converte o resultado da aplicação em JSON."""
        return cls(
            caminho_pasta=resultado.caminho_pasta,
            itens_filhos=[
                EntradaArquivoSchema(
                    nome=entrada.nome,
                    caminho_relativo=entrada.caminho_relativo,
                    tamanho_bytes=entrada.tamanho_bytes,
                    eh_pasta=entrada.eh_pasta,
                    eh_link_simbolico=entrada.eh_link_simbolico,
                    data_modificacao_iso=entrada.data_modificacao_iso,
                )
                for entrada in resultado.itens_filhos
            ],
            total=resultado.total,
        )


class FavoritoSchema(BaseModel):
    """Favorito devolvido pela API."""

    model_config = ConfigDict(frozen=True, from_attributes=False)

    titulo: str
    url: str
    data_adicao: str | None = None
    caminho_da_pasta: tuple[str, ...] = ()


class ResultadoImportacaoSchema(BaseModel):
    """Resultado público da importação."""

    model_config = ConfigDict(frozen=True, from_attributes=False)

    total: int
    bookmarks: list[FavoritoSchema]


class ItemExportacaoFavoritoSchema(BaseModel):
    """Favorito enviado para exportação."""

    model_config = ConfigDict(frozen=True)

    titulo: str
    url: str
    data_adicao: str | None = None
    caminho_da_pasta: tuple[str, ...] = ()


class PedidoExportacaoFavoritosSchema(BaseModel):
    """Payload público de exportação.

    `format` e `favoritos` são parte do contrato atual.
    """

    model_config = ConfigDict(frozen=True)

    format: str = "json"
    bookmarks: tuple[ItemExportacaoFavoritoSchema, ...] = ()


def obter_caso_uso_listagem(request: Request) -> ListarDiretorios:
    """Obtém o caso de uso publicado na composição da aplicação."""
    return cast(
        ListarDiretorios,
        request.app.state.dependencias.listar_diretorios,
    )


router_saude = APIRouter(tags=["saúde"])


@router_saude.get("/backend_ok")
def verificar_backend() -> dict[str, str]:
    """Indica que o processo backend responde."""
    return {"status": "ok"}


@router_saude.get("/frontend_ok")
def verificar_interface(request: Request) -> dict[str, str | bool]:
    """Indica prontidão e se a interface UI está ativada."""
    return {
        "status": "ok",
        "ui_enabled": bool(request.app.state.configuracoes.interface_usuario_ativada),
    }


router_arquivos = APIRouter(prefix="/arquivos", tags=["arquivos"])


@router_arquivos.get("", response_model=ResultadoListagemDiretorioSchema)
def listar_diretorio(
    path: str = ".",
    caso_uso: ListarDiretorios = Depends(obter_caso_uso_listagem),  # noqa: B008
) -> ResultadoListagemDiretorioSchema:
    """Lista um diretório relativo à raiz permitida."""
    return ResultadoListagemDiretorioSchema.a_partir_de_resultado(caso_uso.listar_diretorio(path))


TAMANHO_BLOCO_UPLOAD = 64 * 1024


async def _ler_upload_limitado(arquivo: UploadFile, limite_bytes: int) -> bytes:
    """Lê o upload em blocos e aborta com 413 assim que passar do limite."""
    blocos: list[bytes] = []
    total_bytes = 0
    while bloco := await arquivo.read(TAMANHO_BLOCO_UPLOAD):
        total_bytes += len(bloco)
        if total_bytes > limite_bytes:
            raise HTTPException(
                status_code=413,
                detail=f"Arquivo excede o limite de {limite_bytes} bytes",
            )
        blocos.append(bloco)
    return b"".join(blocos)


router_favoritos = APIRouter(tags=["favoritos"])


@router_favoritos.post("/import", response_model=ResultadoImportacaoSchema)
async def importar_favoritos(
    request: Request,
    file: UploadFile,
) -> ResultadoImportacaoSchema:
    """Importa um HTML sem persistir favoritos."""
    limite_upload = request.app.state.configuracoes.tamanho_maximo_upload
    conteudo = await _ler_upload_limitado(file, limite_upload)
    try:
        resultado = ImportarFavoritos().importar_html(
            nome_arquivo=file.filename or "",
            conteudo=conteudo,
            tamanho_maximo_upload=request.app.state.configuracoes.tamanho_maximo_upload,
        )
    except ArquivoFavoritoInvalido as erro:
        raise HTTPException(status_code=400, detail=str(erro)) from erro
    except ArquivoFavoritoMuitoGrande as erro:
        raise HTTPException(status_code=413, detail=str(erro)) from erro

    return ResultadoImportacaoSchema(
        total=len(resultado.favoritos),
        bookmarks=[
            FavoritoSchema(
                titulo=favorito.titulo,
                url=favorito.url,
                data_adicao=favorito.data_adicao,
                caminho_da_pasta=favorito.caminho_da_pasta,
            )
            for favorito in resultado.favoritos
        ],
    )


@router_favoritos.post("/export")
def exportar_favoritos(payload: PedidoExportacaoFavoritosSchema) -> Response:
    """Exporta favoritos em JSON, CSV ou Markdown."""
    itens = tuple(
        ItemExportacaoFavorito(
            titulo=favorito.titulo,
            url=favorito.url,
            data_adicao=favorito.data_adicao,
            caminho_da_pasta=favorito.caminho_da_pasta,
        )
        for favorito in payload.bookmarks
    )
    try:
        conteudo = ExportarFavoritos().exportar(
            favoritos=itens,
            formato_exportacao=payload.format,
        )
    except FormatoExportacaoNaoSuportado as erro:
        raise HTTPException(status_code=400, detail=str(erro)) from erro

    formato = payload.format.lower().lstrip(".")
    tipo_midia = {
        "json": "application/json",
        "csv": "text/csv",
        "markdown": "text/markdown",
        "md": "text/markdown",
    }.get(formato, "text/markdown")
    return Response(content=conteudo, media_type=tipo_midia)


def registrar_tratadores_erros(aplicacao: FastAPI) -> None:
    """Mapeia exceções de domínio em respostas HTTP."""

    def registrar(
        tipo_excecao: type[Exception],
        codigo_status: int,
        codigo: str,
    ) -> None:
        async def tratar(request: Request, erro: Exception) -> JSONResponse:
            del request
            return JSONResponse(
                status_code=codigo_status,
                content={"error": codigo, "detail": str(erro)},
            )

        aplicacao.add_exception_handler(tipo_excecao, tratar)

    registrar(CaminhoInvalido, 400, "invalid_path")
    registrar(TentativaDeSairDaRaiz, 400, "path_traversal")
    registrar(CaminhoInexistente, 404, "not_found")
    registrar(CaminhoEsperadoDiretorio, 400, "not_a_directory")
    registrar(AcessoNegado, 403, "access_denied")
    registrar(LinkSimbolicoForaDaRaiz, 403, "symlink_escape")
