"""Endpoints relacionados a bookmarks."""

from fastapi import APIRouter, File, HTTPException, UploadFile, status

from backend.app import config
from backend.app.schemas.bookmark import (
    BookmarkImportadoSchema,
    ImportResultadoSchema,
)
from backend.app.services.bookmark_parser import BookmarkImportado, parse_bookmarks

router = APIRouter(
    prefix="/api/bookmarks",
    tags=["bookmarks"],
)

_EXTENSOES_ACEITAS: tuple[str, ...] = (".html", ".htm")


@router.post(
    path="/import",
    response_model=ImportResultadoSchema,
    status_code=status.HTTP_200_OK,
    summary="Importa bookmarks de um HTML exportado do navegador",
)
def import_bookmarks(
    file: UploadFile = File(default=..., description="Arquivo HTML exportado"),  # noqa: B008
) -> ImportResultadoSchema:
    """Extrai os bookmarks de um arquivo HTML exportado por um navegador.

    Não persiste nada — apenas parseia e devolve os bookmarks encontrados.
    Persistência virá em uma próxima iteração (ver `app/database/models.py`).
    """
    nome: str = file.filename or ""
    if not nome.lower().endswith(_EXTENSOES_ACEITAS):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Arquivo deve ter extensão {' ou '.join(_EXTENSOES_ACEITAS)}",
        )

    file.file.seek(0, 2)
    tamanho: int = file.file.tell()
    file.file.seek(0)
    if tamanho > config.MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=(
                f"Arquivo excede o limite de {config.MAX_UPLOAD_BYTES} bytes ({tamanho} recebidos)"
            ),
        )

    conteudo_bytes: bytes = file.file.read()
    if not conteudo_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Arquivo vazio",
        )

    try:
        html: str = conteudo_bytes.decode(encoding="utf-8-sig")
    except UnicodeDecodeError as erro:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Arquivo não é UTF-8 válido: {erro}",
        ) from erro

    bookmarks: list[BookmarkImportado] = parse_bookmarks(html_content=html)
    return ImportResultadoSchema(
        total=len(bookmarks),
        bookmarks=[
            BookmarkImportadoSchema(
                titulo=bookmark.titulo,
                url=bookmark.url,
                add_date=bookmark.add_date,
                caminho_da_pasta=list(bookmark.caminho_da_pasta),
            )
            for bookmark in bookmarks
        ],
    )
