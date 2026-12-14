"""Casos de uso puros para importar e exportar favoritos."""

import csv
import io
import json
from dataclasses import dataclass

from src.dominio.favoritos import Favorito, interpretar_favoritos_html

CABECALHOS_CSV = ("title", "url", "data_adicao", "folder_path")
EXTENSOES_HTML = frozenset({"html", "htm"})
FORMATOS_MARKDOWN = frozenset({"markdown", "md"})
FORMATOS_SUPORTADOS = frozenset({"json", "csv"} | FORMATOS_MARKDOWN)


@dataclass(frozen=True)
class FavoritoImportado:
    """Favorito já validado e pronto para resposta da API."""

    titulo: str
    url: str
    data_adicao: str | None
    caminho_da_pasta: tuple[str, ...]


@dataclass(frozen=True)
class ResultadoImportacao:
    """Resultado puro da importação."""

    favoritos: tuple[FavoritoImportado, ...]


@dataclass(frozen=True)
class ItemExportacaoFavorito:
    """Dados necessários para exportar um favorito."""

    titulo: str
    url: str
    data_adicao: str | None = None
    caminho_da_pasta: tuple[str, ...] = ()


class ArquivoFavoritoInvalido(ValueError):  # noqa: N818
    """Arquivo enviado não atende às regras de importação."""


class ArquivoFavoritoMuitoGrande(ValueError):  # noqa: N818
    """Arquivo enviado ultrapassa o limite configurado."""


class FormatoExportacaoNaoSuportado(ValueError):  # noqa: N818
    """Formato de exportação não suportado."""


class ImportarFavoritos:
    """Valida o arquivo bruto e transforma HTML em favoritos."""

    def importar_html(
        self,
        *,
        nome_arquivo: str,
        conteudo: bytes,
        tamanho_maximo_upload: int,
    ) -> ResultadoImportacao:
        """Importa sem depender de HTTP ou Pydantic."""
        extensao = nome_arquivo.rsplit(".", maxsplit=1)[-1].lower()
        if extensao not in EXTENSOES_HTML:
            raise ArquivoFavoritoInvalido("O arquivo precisa ter extensão HTML ou HTM")
        if not conteudo:
            raise ArquivoFavoritoInvalido("Arquivo vazio")
        if len(conteudo) > tamanho_maximo_upload:
            raise ArquivoFavoritoMuitoGrande("Arquivo acima do limite permitido")

        try:
            conteudo_html = conteudo.decode("utf-8-sig")
        except UnicodeDecodeError as erro:
            raise ArquivoFavoritoInvalido("Arquivo não está em UTF-8") from erro

        favoritos: list[Favorito] = interpretar_favoritos_html(conteudo_html)
        return ResultadoImportacao(
            favoritos=tuple(
                FavoritoImportado(
                    titulo=favorito.titulo,
                    url=favorito.url,
                    data_adicao=favorito.data_adicao,
                    caminho_da_pasta=favorito.caminho_da_pasta,
                )
                for favorito in favoritos
            )
        )


class ExportarFavoritos:
    """Converte favoritos em JSON, CSV ou Markdown."""

    def exportar(
        self,
        *,
        favoritos: tuple[ItemExportacaoFavorito, ...],
        formato_exportacao: str,
    ) -> str:
        """Exporta a coleção no formato solicitado."""
        formato_normalizado = formato_exportacao.lower().lstrip(".")
        if formato_normalizado not in FORMATOS_SUPORTADOS:
            raise FormatoExportacaoNaoSuportado(f"Formato não suportado: {formato_exportacao}")
        if formato_normalizado == "json":
            return self._exportar_json(favoritos)
        if formato_normalizado == "csv":
            return self._exportar_csv(favoritos)
        return self._exportar_markdown(favoritos)

    @staticmethod
    def _exportar_json(favoritos: tuple[ItemExportacaoFavorito, ...]) -> str:
        dados = [
            {
                "title": favorito.titulo,
                "url": favorito.url,
                "data_adicao": favorito.data_adicao,
                "folder_path": list(favorito.caminho_da_pasta),
            }
            for favorito in favoritos
        ]
        return json.dumps(dados, ensure_ascii=False, indent=2)

    @staticmethod
    def _exportar_csv(favoritos: tuple[ItemExportacaoFavorito, ...]) -> str:
        saida = io.StringIO()
        escritor = csv.writer(saida, lineterminator="\n")
        escritor.writerow(CABECALHOS_CSV)
        for favorito in favoritos:
            valores = (
                favorito.titulo,
                favorito.url,
                favorito.data_adicao or "",
                "/".join(favorito.caminho_da_pasta),
            )
            escritor.writerow(ExportarFavoritos._neutralizar_formula(valor) for valor in valores)
        return saida.getvalue()

    @staticmethod
    def _exportar_markdown(favoritos: tuple[ItemExportacaoFavorito, ...]) -> str:
        linhas = [
            "# Favoritos Exportados",
            "",
            f"Total de links: {len(favoritos)}",
            "",
            "| Título | URL | Pasta | Data de adição |",
            "| :--- | :--- | :--- | :--- |",
        ]
        for favorito in favoritos:
            titulo = favorito.titulo.replace("|", "\\|")
            url = favorito.url.replace("\\", "\\\\").replace("|", "\\|")
            pasta = "/".join(favorito.caminho_da_pasta).replace("|", "\\|")
            data = favorito.data_adicao or ""
            linhas.append(f"| {titulo} | `{url}` | {pasta} | {data} |")
        return "\n".join(linhas) + "\n"

    @staticmethod
    def _neutralizar_formula(valor: str) -> str:
        if valor.lstrip().startswith(("=", "+", "-", "@")):
            return f"'{valor}"
        return valor
