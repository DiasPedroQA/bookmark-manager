"""Adapter concreto de filesystem usando pathlib e os."""

from __future__ import annotations

import os
import stat
from datetime import UTC, datetime
from pathlib import Path

from src.dominio.sistema_arquivos import (
    AcessoNegado,
    CaminhoEsperadoDiretorio,
    CaminhoInexistente,
    CaminhoRelativo,
    Diretorio,
    EntradaArquivo,
    LinkSimbolicoForaDaRaiz,
    PortaSistemaArquivos,
)

_SUFIXOS_IGNORADOS = (".db", ".db-journal", ".db-wal", ".db-shm")

class RaizSistemaArquivos:
    """Raiz absoluta preparada para uso pelo adapter."""

    def __init__(self, raiz: Path) -> None:
        """Recebe a raiz configurada."""
        self._raiz: Path = raiz.expanduser().resolve()

    @property
    def raiz(self) -> str:
        """Retorna a raiz absoluta."""
        return str(self._raiz)

    def preparar(self) -> None:
        """Cria a raiz ou valida que ela é um diretório."""
        if self._raiz.exists() and not self._raiz.is_dir():
            raise CaminhoEsperadoDiretorio(f"Raiz não é diretório: {self._raiz}")
        self._raiz.mkdir(parents=True, exist_ok=True)


class AdaptadorSistemaArquivosPathlib(PortaSistemaArquivos):
    """Adapter concreto único que conhece pathlib e os."""

    def __init__(self, raiz_sistema_arquivos: RaizSistemaArquivos) -> None:
        """Recebe a raiz já preparada."""
        self._raiz_sistema_arquivos: RaizSistemaArquivos = raiz_sistema_arquivos

    def listar_diretorio(self, caminho_pasta: CaminhoRelativo) -> Diretorio:
        """Lista entradas visíveis dentro da raiz."""
        caminho_absoluto: str = caminho_pasta.resolver_dentro_da_raiz(
            raiz=self._raiz_sistema_arquivos.raiz
        )
        caminho_real: str = os.path.realpath(caminho_absoluto)
        self._rejeitar_escape(caminho_real)

        try:
            with os.scandir(caminho_real) as entradas:
                entradas_materializadas: list[os.DirEntry[str]] = list(entradas)
        except FileNotFoundError as erro:
            raise CaminhoInexistente(f"{caminho_pasta.caminho_bruto} não existe") from erro
        except NotADirectoryError as erro:
            raise CaminhoEsperadoDiretorio(
                f"{caminho_pasta.caminho_bruto} não é diretório"
            ) from erro
        except PermissionError as erro:
            raise AcessoNegado(f"Sem acesso a {caminho_pasta.caminho_bruto}") from erro

        resultado: list[EntradaArquivo] = []
        for entrada in entradas_materializadas:
            if any(
                entrada.name.endswith(sufixo)
                for sufixo in _SUFIXOS_IGNORADOS
            ):
                continue
            try:
                eh_link_simbolico: bool = entrada.is_symlink()
                caminho_entrada_real: str = os.path.realpath(entrada.path)
                if eh_link_simbolico and not self._esta_dentro(caminho_real=caminho_entrada_real):
                    continue
                metadados: os.stat_result = entrada.stat(follow_symlinks=True)
                caminho_relativo: Path = (
                    Path(entrada.path)
                    .absolute()
                    .relative_to(Path(self._raiz_sistema_arquivos.raiz))
                )
                caminho_relativo_dominio = CaminhoRelativo(
                    caminho_bruto=caminho_relativo.as_posix()
                )
            except (FileNotFoundError, PermissionError, ValueError):
                continue

            resultado.append(
                EntradaArquivo(
                    nome=entrada.name,
                    caminho_arquivo=caminho_relativo_dominio,
                    tamanho_bytes=metadados.st_size,
                    eh_link_simbolico=eh_link_simbolico,
                    data_modificacao=datetime.fromtimestamp(
                        metadados.st_mtime,
                        UTC,
                    ),
                    eh_pasta=stat.S_ISDIR(metadados.st_mode),
                )
            )

        return Diretorio(
            caminho_pasta=caminho_pasta,
            itens_filhos=tuple(resultado),
        )

    def _rejeitar_escape(self, caminho_real: str) -> None:
        if not self._esta_dentro(caminho_real):
            raise LinkSimbolicoForaDaRaiz("caminho aponta para fora da raiz")

    def _esta_dentro(self, caminho_real: str) -> bool:
        return Path(caminho_real).is_relative_to(Path(self._raiz_sistema_arquivos.raiz))
