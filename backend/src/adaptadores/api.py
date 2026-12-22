"""Schemas, dependências e routers HTTP da aplicação."""

from __future__ import annotations

from typing import Annotated, cast

from fastapi import (
    APIRouter,
    Depends,
    FastAPI,
    HTTPException,
    Query,
    Request,
    Response,
    UploadFile,
)
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict

from src.aplicacao.listar_diretorios import ListarDiretorios, ResultadoListagemDiretorio
from src.aplicacao.operacoes_favoritos import (
    ArquivoFavoritoInvalido,
    ArquivoFavoritoMuitoGrande,
    AtualizarFavorito,
    ExportarFavoritos,
    FavoritoNaoEncontrado,
    FormatoExportacaoNaoSuportado,
    ImportarFavoritos,
    ListarFavoritos,
    ObterFavorito,
    RemoverFavorito,
    ResultadoImportacao,
    ResultadoListagemFavoritos,
    UrlJaExiste,
)
from src.dominio.modelo_favoritos import Favorito, FiltrosFavorito
from src.dominio.sistema_arquivos import (
    AcessoNegado,
    CaminhoEsperadoDiretorio,
    CaminhoInexistente,
    CaminhoInvalido,
    LinkSimbolicoForaDaRaiz,
    TentativaDeSairDaRaiz,
)

TAMANHO_BLOCO_UPLOAD = 64 * 1024


# --------------------------------------------------------------------------- #
# Schemas
# --------------------------------------------------------------------------- #
class EntradaArquivoSchema(BaseModel):
    """Entrada de diretório visível dentro da raiz."""

    model_config = ConfigDict(frozen=True, from_attributes=False)

    nome: str
    caminho_relativo: str
    tamanho_bytes: int
    eh_pasta: bool
    eh_link_simbolico: bool
    data_modificacao_iso: str


class ResultadoListagemDiretorioSchema(BaseModel):
    """Resultado serializável de uma listagem de diretório."""

    model_config = ConfigDict(frozen=True, from_attributes=False)

    caminho_pasta: str
    itens_filhos: list[EntradaArquivoSchema]
    total: int

    @classmethod
    def a_partir_de_resultado(
        cls, resultado: ResultadoListagemDiretorio
    ) -> ResultadoListagemDiretorioSchema:
        """Cria uma instância do schema a partir do resultado puro."""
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
    """Representação serializável de um favorito."""

    model_config = ConfigDict(frozen=True, from_attributes=False)

    id: int
    titulo: str
    url: str
    data_adicao: str | None = None
    modificado_em: str | None = None
    caminho_da_pasta: tuple[str, ...] = ()
    etiquetas: tuple[str, ...] = ()
    tem_icone: bool = False

    @classmethod
    def a_partir_de_favorito(cls, favorito: Favorito) -> FavoritoSchema:
        """Cria uma instância do schema a partir de um favorito."""
        return cls(
            id=favorito.id_favorito or 0,
            titulo=favorito.titulo,
            url=favorito.url,
            data_adicao=favorito.data_adicao,
            modificado_em=favorito.modificado_em,
            caminho_da_pasta=favorito.caminho_da_pasta,
            etiquetas=favorito.etiquetas,
            tem_icone=favorito.icone is not None,
        )


class ResultadoImportacaoSchema(BaseModel):
    """Resultado serializável de uma importação de favoritos."""

    model_config = ConfigDict(frozen=True)

    total: int
    novos: int
    mesclados: int
    bookmarks: list[FavoritoSchema]


class ResultadoListagemFavoritosSchema(BaseModel):
    """Resultado serializável de uma listagem de favoritos."""

    model_config = ConfigDict(frozen=True)

    itens: list[FavoritoSchema]
    total: int


class PedidoAtualizacaoFavoritoSchema(BaseModel):
    """Payload de atualização de favorito."""

    model_config = ConfigDict(frozen=True)

    titulo: str | None = None
    url: str | None = None
    etiquetas: tuple[str, ...] | None = None
    caminho_da_pasta: tuple[str, ...] | None = None


# --------------------------------------------------------------------------- #
# Dependências
# --------------------------------------------------------------------------- #
def obter_caso_uso_listagem(request: Request) -> ListarDiretorios:
    """Obtém o caso de uso de listagem de diretórios da aplicação."""
    return cast(
        ListarDiretorios,
        request.app.state.dependencias.listar_diretorios,
    )


def obter_importar_favoritos(request: Request) -> ImportarFavoritos:
    """Obtém o caso de uso de importação de favoritos da aplicação."""
    return cast(
        ImportarFavoritos,
        request.app.state.dependencias.importar_favoritos,
    )


def obter_exportar_favoritos(request: Request) -> ExportarFavoritos:
    """Obtém o caso de uso de exportação de favoritos da aplicação."""
    return cast(
        ExportarFavoritos,
        request.app.state.dependencias.exportar_favoritos,
    )


def obter_listar_favoritos(request: Request) -> ListarFavoritos:
    """Obtém o caso de uso de listagem de favoritos da aplicação."""
    return cast(
        ListarFavoritos,
        request.app.state.dependencias.listar_favoritos,
    )


def obter_obter_favorito(request: Request) -> ObterFavorito:
    """Obtém o caso de uso de obtenção de favorito da aplicação."""
    return cast(
        ObterFavorito,
        request.app.state.dependencias.obter_favorito,
    )


def obter_atualizar_favorito(request: Request) -> AtualizarFavorito:
    """Obtém o caso de uso de atualização de favorito da aplicação."""
    return cast(
        AtualizarFavorito,
        request.app.state.dependencias.atualizar_favorito,
    )


def obter_remover_favorito(request: Request) -> RemoverFavorito:
    """Obtém o caso de uso de remoção de favorito da aplicação."""
    return cast(
        RemoverFavorito,
        request.app.state.dependencias.remover_favorito,
    )


# --------------------------------------------------------------------------- #
# Aliases de dependência/query (Annotated -> elimina Ruff B008)
# --------------------------------------------------------------------------- #
CasoUsoListagem = Annotated[ListarDiretorios, Depends(obter_caso_uso_listagem)]
CasoUsoImportacao = Annotated[ImportarFavoritos, Depends(obter_importar_favoritos)]
CasoUsoExportacao = Annotated[ExportarFavoritos, Depends(obter_exportar_favoritos)]
CasoUsoListarFavoritos = Annotated[ListarFavoritos, Depends(obter_listar_favoritos)]
CasoUsoObterFavorito = Annotated[ObterFavorito, Depends(obter_obter_favorito)]
CasoUsoAtualizarFavorito = Annotated[AtualizarFavorito, Depends(obter_atualizar_favorito)]
CasoUsoRemoverFavorito = Annotated[RemoverFavorito, Depends(obter_remover_favorito)]

FormatoExportacao = Annotated[str, Query(alias="format")]
LimiteQuery = Annotated[int | None, Query(ge=0)]
DeslocamentoQuery = Annotated[int, Query(ge=0)]


def _filtros_de_query(
    *,
    q: str | None,
    tag: str | None,
    pasta: str | None,
    ordenacao: str,
    limite: int | None = None,
    deslocamento: int = 0,
) -> FiltrosFavorito:
    """Monta ``FiltrosFavorito`` a partir dos parâmetros de query; 400 se inválido."""
    try:
        return FiltrosFavorito(
            texto=q,
            tag=tag,
            pasta=pasta,
            ordenacao=ordenacao,
            limite=limite,
            deslocamento=deslocamento,
        )
    except ValueError as erro:
        raise HTTPException(status_code=400, detail=str(erro)) from erro


# --------------------------------------------------------------------------- #
# Router: saúde
# --------------------------------------------------------------------------- #
router_saude = APIRouter(tags=["saúde"])


@router_saude.get(path="/backend_ok")
def verificar_backend() -> dict[str, str]:
    """Verifica se o backend está operacional."""
    return {"status": "ok"}


@router_saude.get("/frontend_ok")
def verificar_interface(request: Request) -> dict[str, str | bool]:
    """Verifica se a interface do usuário está habilitada."""
    return {
        "status": "ok",
        "ui_enabled": bool(request.app.state.configuracoes.interface_usuario_ativada),
    }


# --------------------------------------------------------------------------- #
# Router: arquivos
# --------------------------------------------------------------------------- #
router_arquivos = APIRouter(prefix="/arquivos", tags=["arquivos"])


@router_arquivos.get(path="/listagem", response_model=ResultadoListagemDiretorioSchema)
def listar_diretorio(
    caso_uso: CasoUsoListagem,
    path: str = ".",
) -> ResultadoListagemDiretorioSchema:
    """Lista o conteúdo de um diretório relativo à raiz configurada."""
    return ResultadoListagemDiretorioSchema.a_partir_de_resultado(
        resultado=caso_uso.listar_diretorio(caminho_relativo=path)
    )


# --------------------------------------------------------------------------- #
# Router: favoritos
# --------------------------------------------------------------------------- #
router_favoritos = APIRouter(tags=["favoritos"])


async def _ler_upload_limitado(arquivo: UploadFile, limite_bytes: int) -> bytes:
    """Lê o upload em blocos e levanta 413 se o total exceder ``limite_bytes``."""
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


@router_favoritos.post(path="/importacao", response_model=ResultadoImportacaoSchema)
async def importar_favoritos(
    request: Request,
    file: UploadFile,
    caso_uso: CasoUsoImportacao,
) -> ResultadoImportacaoSchema:
    """Importa favoritos a partir de um arquivo HTML exportado de navegadores."""
    limite_upload = request.app.state.configuracoes.tamanho_maximo_upload
    conteudo: bytes = await _ler_upload_limitado(arquivo=file, limite_bytes=limite_upload)
    try:
        resultado: ResultadoImportacao = caso_uso.importar_html(
            nome_arquivo=file.filename or "",
            conteudo=conteudo,
            tamanho_maximo_upload=limite_upload,
        )
    except ArquivoFavoritoInvalido as erro:
        raise HTTPException(status_code=400, detail=str(erro)) from erro
    except ArquivoFavoritoMuitoGrande as erro:
        raise HTTPException(status_code=413, detail=str(erro)) from erro

    return ResultadoImportacaoSchema(
        total=len(resultado.favoritos),
        novos=resultado.novos,
        mesclados=resultado.mesclados,
        bookmarks=[FavoritoSchema.a_partir_de_favorito(favorito=f) for f in resultado.favoritos],
    )


@router_favoritos.get(path="/exportacao")
def exportar_favoritos(
    caso_uso: CasoUsoExportacao,
    formato: FormatoExportacao = "json",
    q: str | None = None,
    tag: str | None = None,
    pasta: str | None = None,
    ordenacao: str = "data_desc",
) -> Response:
    """Exporta favoritos em formato JSON, CSV ou Markdown."""
    filtros: FiltrosFavorito = _filtros_de_query(q=q, tag=tag, pasta=pasta, ordenacao=ordenacao)
    try:
        conteudo: str = caso_uso.exportar(filtros=filtros, formato_exportacao=formato)
    except FormatoExportacaoNaoSuportado as erro:
        raise HTTPException(status_code=400, detail=str(erro)) from erro

    formato_normalizado: str = formato.lower().lstrip(".")
    tipo_midia = {
        "json": "application/json",
        "csv": "text/csv",
        "markdown": "text/markdown",
        "md": "text/markdown",
    }.get(formato_normalizado, "text/markdown")
    return Response(content=conteudo, media_type=tipo_midia)


@router_favoritos.get(path="", response_model=ResultadoListagemFavoritosSchema)
def listar_favoritos(
    caso_uso: CasoUsoListarFavoritos,
    q: str | None = None,
    tag: str | None = None,
    pasta: str | None = None,
    ordenacao: str = "data_desc",
    limite: LimiteQuery = None,
    deslocamento: DeslocamentoQuery = 0,
) -> ResultadoListagemFavoritosSchema:
    """Lista favoritos com filtros opcionais de pesquisa, tag e pasta."""
    filtros: FiltrosFavorito = _filtros_de_query(
        q=q,
        tag=tag,
        pasta=pasta,
        ordenacao=ordenacao,
        limite=limite,
        deslocamento=deslocamento,
    )
    resultado: ResultadoListagemFavoritos = caso_uso.listar(filtros)
    return ResultadoListagemFavoritosSchema(
        itens=[FavoritoSchema.a_partir_de_favorito(favorito=f) for f in resultado.itens],
        total=resultado.total,
    )


@router_favoritos.get(path="/{favorito_id}", response_model=FavoritoSchema)
def obter_favorito(
    favorito_id: int,
    caso_uso: CasoUsoObterFavorito,
) -> FavoritoSchema:
    """Obtém um favorito pelo identificador."""
    favorito: Favorito | None = caso_uso.obter(id_favorito=favorito_id)
    if favorito is None:
        raise HTTPException(status_code=404, detail=f"Favorito #{favorito_id} não encontrado")
    return FavoritoSchema.a_partir_de_favorito(favorito)


@router_favoritos.patch(path="/{favorito_id}", response_model=FavoritoSchema)
def atualizar_favorito(
    favorito_id: int,
    payload: PedidoAtualizacaoFavoritoSchema,
    caso_uso: CasoUsoAtualizarFavorito,
) -> FavoritoSchema:
    """Atualiza campos de um favorito; detecta colisão de URL canônica."""
    favorito: Favorito = caso_uso.atualizar(
        id_favorito=favorito_id,
        titulo=payload.titulo,
        url=payload.url,
        etiquetas=payload.etiquetas,
        caminho_da_pasta=payload.caminho_da_pasta,
    )
    return FavoritoSchema.a_partir_de_favorito(favorito)


@router_favoritos.delete(path="/{favorito_id}", status_code=204)
def remover_favorito(
    favorito_id: int,
    caso_uso: CasoUsoRemoverFavorito,
) -> Response:
    """Remove um favorito pelo identificador."""
    removido: bool = caso_uso.remover(id_favorito=favorito_id)
    if not removido:
        raise HTTPException(status_code=404, detail=f"Favorito #{favorito_id} não encontrado")
    return Response(status_code=204)


@router_favoritos.get(path="/{favorito_id}/icone")
def obter_icone(
    favorito_id: int,
    caso_uso: CasoUsoObterFavorito,
) -> Response:
    """Obtém o ícone de um favorito pelo identificador."""
    favorito: Favorito | None = caso_uso.obter(id_favorito=favorito_id)
    if favorito is None or favorito.icone is None:
        raise HTTPException(status_code=404, detail="Ícone não encontrado")
    return Response(
        content=favorito.icone.dados,
        media_type=favorito.icone.mime,
    )


# --------------------------------------------------------------------------- #
# Handlers de erro
# --------------------------------------------------------------------------- #
def registrar_tratadores_erros(aplicacao: FastAPI) -> None:
    """Registra tratadores de exceções personalizadas na aplicação FastAPI."""

    def registrar(
        tipo_excecao: type[Exception],
        codigo_status: int,
        codigo: str,
    ) -> None:
        """Registra um tratador de exceção para um tipo específico."""

        async def tratar(request: Request, erro: Exception) -> JSONResponse:
            """Converte a exceção em resposta JSON padronizada."""
            del request
            return JSONResponse(
                status_code=codigo_status,
                content={"error": codigo, "detail": str(erro)},
            )

        aplicacao.add_exception_handler(exc_class_or_status_code=tipo_excecao, handler=tratar)

    registrar(tipo_excecao=CaminhoInvalido, codigo_status=400, codigo="invalid_path")
    registrar(tipo_excecao=TentativaDeSairDaRaiz, codigo_status=400, codigo="path_traversal")
    registrar(tipo_excecao=CaminhoInexistente, codigo_status=404, codigo="not_found")
    registrar(tipo_excecao=CaminhoEsperadoDiretorio, codigo_status=400, codigo="not_a_directory")
    registrar(tipo_excecao=AcessoNegado, codigo_status=403, codigo="access_denied")
    registrar(tipo_excecao=LinkSimbolicoForaDaRaiz, codigo_status=403, codigo="symlink_escape")
    registrar(tipo_excecao=FavoritoNaoEncontrado, codigo_status=404, codigo="favorito_not_found")

    async def tratar_url_ja_existe(request: Request, erro: Exception) -> JSONResponse:
        """Tratador de exceção para UrlJaExiste, retornando 409 Conflict."""
        del request
        assert isinstance(erro, UrlJaExiste)
        return JSONResponse(
            status_code=409,
            content={
                "error": "url_already_exists",
                "detail": str(erro),
                "conflito_com": erro.conflito_com_id,
            },
        )

    aplicacao.add_exception_handler(
        exc_class_or_status_code=UrlJaExiste, handler=tratar_url_ja_existe
    )
