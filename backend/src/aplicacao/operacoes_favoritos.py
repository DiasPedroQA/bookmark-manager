# pylint: disable=line-too-long

"""Casos de uso puros para importar, listar, atualizar e exportar favoritos."""

from __future__ import annotations

import csv
import io
import json
from _csv import Writer
from dataclasses import dataclass, replace

from src.dominio.modelo_favoritos import (
    Favorito,
    FiltrosFavorito,
    PortaRepositorioFavoritos,
    UrlCanonica,
    interpretar_favoritos_html,
    mesclar_favoritos,
)

CABECALHOS_CSV = ("title", "url", "data_adicao", "folder_path")
EXTENSOES_HTML: frozenset[str] = frozenset({"html", "htm"})
FORMATOS_MARKDOWN: frozenset[str] = frozenset({"markdown", "md"})
FORMATOS_SUPORTADOS: frozenset[str] = frozenset({"json", "csv"} | FORMATOS_MARKDOWN)


# --------------------------------------------------------------------------- #
# Exceções de aplicação
# --------------------------------------------------------------------------- #
class ArquivoFavoritoInvalido(ValueError):  # noqa: N818
    """Arquivo enviado não atende às regras de importação."""


class ArquivoFavoritoMuitoGrande(ValueError):  # noqa: N818
    """Arquivo enviado ultrapassa o limite configurado."""


class FormatoExportacaoNaoSuportado(ValueError):  # noqa: N818
    """Formato de exportação não suportado."""


class FavoritoNaoEncontrado(LookupError):  # noqa: N818
    """Favorito não existe no repositório."""


class UrlJaExiste(ValueError):  # noqa: N818
    """URL canônica já está associada a outro favorito."""

    conflito_com_id: int

    def __init__(self, conflito_com_id: int, url: str) -> None:
        """Registra o id conflitante e a URL que causou a colisão."""
        super().__init__(f"URL já existe no favorito #{conflito_com_id}: {url}")
        self.conflito_com_id = conflito_com_id


# --------------------------------------------------------------------------- #
# Resultados
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class ResultadoImportacao:
    """Resultado puro da importação."""

    favoritos: tuple[Favorito, ...]
    novos: int
    mesclados: int


@dataclass(frozen=True)
class ResultadoListagemFavoritos:
    """Resultado puro de uma listagem."""

    itens: tuple[Favorito, ...]
    total: int


# --------------------------------------------------------------------------- #
# Importação
# --------------------------------------------------------------------------- #
class ImportarFavoritos:
    """Valida o arquivo bruto, parseia HTML e persiste com deduplicação."""

    def __init__(self, repo: PortaRepositorioFavoritos) -> None:
        """Recebe o repositório de favoritos."""
        self._repo: PortaRepositorioFavoritos = repo

    def importar_html(
        self,
        *,
        nome_arquivo: str,
        conteudo: bytes,
        tamanho_maximo_upload: int,
    ) -> ResultadoImportacao:
        """Valida, parseia e persiste os favoritos do HTML Netscape."""
        extensao: str = nome_arquivo.rsplit(".", maxsplit=1)[-1].lower() if "." in nome_arquivo else ""
        if extensao not in EXTENSOES_HTML:
            raise ArquivoFavoritoInvalido("O arquivo precisa ter extensão HTML ou HTM")
        if not conteudo:
            raise ArquivoFavoritoInvalido("Arquivo vazio")
        if len(conteudo) > tamanho_maximo_upload:
            raise ArquivoFavoritoMuitoGrande("Arquivo acima do limite permitido")
        try:
            conteudo_html: str = conteudo.decode("utf-8-sig")
        except UnicodeDecodeError as erro:
            raise ArquivoFavoritoInvalido("Arquivo não está em UTF-8") from erro

        brutos: list[Favorito] = interpretar_favoritos_html(conteudo_html)

        novos = 0
        mesclados = 0
        salvos: list[Favorito] = []

        for favorito in brutos:
            canonica: str | None = favorito.url_canonica
            if canonica is None:
                salvo: Favorito = self._repo.salvar(favorito)
                salvos.append(salvo)
                novos += 1
                continue
            existente: Favorito | None = self._repo.obter_por_url_canonica(url_canonica=canonica)
            if existente is None:
                salvo = self._repo.salvar(favorito)
                salvos.append(salvo)
                novos += 1
            else:
                mesclado: Favorito = mesclar_favoritos(existente, favorito)
                atualizado: Favorito | None = self._repo.atualizar(favorito=mesclado)
                if atualizado is not None:
                    salvos.append(atualizado)
                mesclados += 1

        return ResultadoImportacao(
            favoritos=tuple(salvos),
            novos=novos,
            mesclados=mesclados,
        )


# --------------------------------------------------------------------------- #
# Listagem / consulta
# --------------------------------------------------------------------------- #
class ListarFavoritos:
    """Lista favoritos aplicando filtros e ordenação."""

    def __init__(self, repo: PortaRepositorioFavoritos) -> None:
        """Recebe o repositório de favoritos."""
        self._repo: PortaRepositorioFavoritos = repo

    def listar(self, filtros: FiltrosFavorito) -> ResultadoListagemFavoritos:
        """Lista favoritos e retorna itens + total correspondente."""
        itens: tuple[Favorito, ...] = tuple(self._repo.listar(filtros))
        total: int = self._repo.contar(filtros)
        return ResultadoListagemFavoritos(itens=itens, total=total)


class ObterFavorito:
    """Obtém um favorito pelo id."""

    def __init__(self, repo: PortaRepositorioFavoritos) -> None:
        """Recebe o repositório de favoritos."""
        self._repo: PortaRepositorioFavoritos = repo

    def obter(self, id_favorito: int) -> Favorito | None:
        """Retorna o favorito com o id informado, ou ``None``."""
        return self._repo.obter(id_favorito)


# --------------------------------------------------------------------------- #
# Atualização
# --------------------------------------------------------------------------- #
class AtualizarFavorito:
    """Atualiza campos de um favorito; detecta colisão de URL canônica."""

    def __init__(self, repo: PortaRepositorioFavoritos) -> None:
        """Recebe o repositório de favoritos."""
        self._repo: PortaRepositorioFavoritos = repo

    def atualizar(
        self,
        id_favorito: int,
        *,
        titulo: str | None = None,
        url: str | None = None,
        etiquetas: tuple[str, ...] | None = None,
        caminho_da_pasta: tuple[str, ...] | None = None,
    ) -> Favorito:
        """Atualiza os campos informados do favorito.

        Raises:
            FavoritoNaoEncontrado: Se o id não existir.
            UrlJaExiste: Se a nova URL colidir com outro favorito.
        """
        existente: Favorito | None = self._repo.obter(id_favorito)
        if existente is None:
            raise FavoritoNaoEncontrado(f"Favorito #{id_favorito} não encontrado")

        campos: dict[str, object] = {}
        if titulo is not None:
            campos["titulo"] = titulo
        if url is not None:
            campos["url"] = url
        if etiquetas is not None:
            campos["etiquetas"] = etiquetas
        if caminho_da_pasta is not None:
            campos["caminho_da_pasta"] = caminho_da_pasta

        novo: Favorito = replace(
            existente,
            titulo=titulo if titulo is not None else existente.titulo,
            url=url if url is not None else existente.url,
            etiquetas=etiquetas if etiquetas is not None else existente.etiquetas,
            caminho_da_pasta=caminho_da_pasta if caminho_da_pasta is not None else existente.caminho_da_pasta,
        )

        if url is not None and url != existente.url:
            canonica: UrlCanonica | None = UrlCanonica.de_url_bruta(url)
            if canonica is not None:
                conflito: Favorito | None = self._repo.obter_por_url_canonica(canonica.valor, ignorar_id=id_favorito)
                if conflito is not None and conflito.id_favorito is not None:
                    raise UrlJaExiste(conflito_com_id=conflito.id_favorito, url=url)

        atualizado: Favorito | None = self._repo.atualizar(favorito=novo)
        if atualizado is None:
            raise FavoritoNaoEncontrado(f"Favorito #{id_favorito} não encontrado")
        return atualizado


# --------------------------------------------------------------------------- #
# Remoção
# --------------------------------------------------------------------------- #
class RemoverFavorito:
    """Remove um favorito pelo id."""

    def __init__(self, repo: PortaRepositorioFavoritos) -> None:
        """Recebe o repositório de favoritos."""
        self._repo: PortaRepositorioFavoritos = repo

    def remover(self, id_favorito: int) -> bool:
        """Remove o favorito; retorna ``True`` se algo foi removido."""
        return self._repo.remover(id_favorito)


# --------------------------------------------------------------------------- #
# Exportação (lê do repositório)
# --------------------------------------------------------------------------- #
class ExportarFavoritos:
    """Converte favoritos filtrados em JSON, CSV ou Markdown."""

    def __init__(self, repo: PortaRepositorioFavoritos) -> None:
        """Recebe o repositório de favoritos."""
        self._repo: PortaRepositorioFavoritos = repo

    def exportar(
        self,
        *,
        filtros: FiltrosFavorito,
        formato_exportacao: str,
    ) -> str:
        """Exporta os favoritos filtrados no formato solicitado.

        Raises:
            FormatoExportacaoNaoSuportado: Se o formato não for suportado.
        """
        formato_normalizado = formato_exportacao.lower().lstrip(".")
        if formato_normalizado not in FORMATOS_SUPORTADOS:
            raise FormatoExportacaoNaoSuportado(f"Formato não suportado: {formato_exportacao}")
        favoritos: tuple[Favorito, ...] = tuple(self._repo.listar(filtros))
        if formato_normalizado == "json":
            return self._exportar_json(favoritos)
        if formato_normalizado == "csv":
            return self._exportar_csv(favoritos)
        return self._exportar_markdown(favoritos)

    @staticmethod
    def _exportar_json(favoritos: tuple[Favorito, ...]) -> str:
        dados: list[dict[str, str | None | list[str] | None]] = [
            {
                "title": f.titulo,
                "url": f.url,
                "data_adicao": f.data_adicao,
                "folder_path": list(f.caminho_da_pasta),
            }
            for f in favoritos
        ]
        return json.dumps(dados, ensure_ascii=False, indent=2)

    @staticmethod
    def _exportar_csv(favoritos: tuple[Favorito, ...]) -> str:
        saida = io.StringIO()
        escritor: Writer = csv.writer(saida, lineterminator="\n")
        escritor.writerow(CABECALHOS_CSV)
        for f in favoritos:
            valores: tuple[str, str, str, str] = (
                f.titulo,
                f.url,
                f.data_adicao or "",
                "/".join(f.caminho_da_pasta),
            )
            escritor.writerow(ExportarFavoritos._neutralizar_formula(valor) for valor in valores)
        return saida.getvalue()

    @staticmethod
    def _exportar_markdown(favoritos: tuple[Favorito, ...]) -> str:
        linhas: list[str] = [
            "# Favoritos Exportados",
            "",
            f"Total de links: {len(favoritos)}",
            "",
            "| Título | URL | Pasta | Data de adição |",
            "| :--- | :--- | :--- | :--- |",
        ]
        for f in favoritos:
            titulo: str = f.titulo.replace("|", "\\|")
            url: str = f.url.replace("\\", "\\\\").replace("|", "\\|")
            pasta: str = "/".join(f.caminho_da_pasta).replace("|", "\\|")
            data: str = f.data_adicao or ""
            linhas.append(f"| {titulo} | `{url}` | {pasta} | {data} |")
        return "\n".join(linhas) + "\n"

    @staticmethod
    def _neutralizar_formula(valor: str) -> str:
        if valor.lstrip().startswith(("=", "+", "-", "@")):
            return f"'{valor}"
        return valor
