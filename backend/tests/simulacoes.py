"""Fake de filesystem usado pelos testes de aplicação."""

from datetime import UTC, datetime

from src.dominio.arquivos import (
    CaminhoEsperadoDiretorio,
    CaminhoInexistente,
    CaminhoRelativo,
    Diretorio,
    EntradaArquivo,
    PortaSistemaArquivos,
)


class SistemaArquivosEmMemoria(PortaSistemaArquivos):
    """Implementação em memória da porta de filesystem."""

    def __init__(self) -> None:
        """Inicializa diretórios e arquivos vazios."""
        self._diretorios: set[str] = {"."}
        self._arquivos: dict[str, int] = {}

    def adicionar_diretorio(self, caminho_pasta: str) -> None:
        """Adiciona um diretório."""
        caminho = CaminhoRelativo(caminho_bruto=caminho_pasta)
        self._diretorios.add(caminho.caminho_bruto)

    def adicionar_arquivo(self, caminho_arquivo: str, tamanho: int = 0) -> None:
        """Adiciona um arquivo."""
        caminho = CaminhoRelativo(caminho_bruto=caminho_arquivo)
        self._arquivos[caminho.caminho_bruto] = tamanho

    def listar_diretorio(self, caminho_pasta: CaminhoRelativo) -> Diretorio:
        """Lista filhos diretos."""
        if caminho_pasta.caminho_bruto not in self._diretorios:
            if caminho_pasta.caminho_bruto in self._arquivos:
                raise CaminhoEsperadoDiretorio(f"{caminho_pasta.caminho_bruto} não é diretório")
            raise CaminhoInexistente(f"{caminho_pasta.caminho_bruto} não existe")

        entradas: list[EntradaArquivo] = []
        prefixo = "." if caminho_pasta.eh_raiz else f"{caminho_pasta.caminho_bruto}/"

        for diretorio in self._diretorios:
            if diretorio in ("", ".", caminho_pasta.caminho_bruto):
                continue

            pai: str | None = diretorio if caminho_pasta.eh_raiz and "/" not in diretorio else None
            if not caminho_pasta.eh_raiz and diretorio.startswith(prefixo):
                resto_diretorio = diretorio[len(prefixo) :]
                if "/" not in resto_diretorio:
                    pai = resto_diretorio

            if pai:
                caminho_entrada = CaminhoRelativo(
                    caminho_bruto=(
                        pai if caminho_pasta.eh_raiz else f"{caminho_pasta.caminho_bruto}/{pai}"
                    )
                )
                entradas.append(
                    EntradaArquivo(
                        nome=caminho_entrada.nome,
                        caminho_arquivo=caminho_entrada,
                        tamanho_bytes=0,
                        eh_link_simbolico=False,
                        data_modificacao=datetime.now(UTC),
                        eh_pasta=True,
                    )
                )

        for arquivo, tamanho in self._arquivos.items():
            if caminho_pasta.eh_raiz:
                if "/" in arquivo:
                    continue
                nome = arquivo
                caminho_entrada = CaminhoRelativo(caminho_bruto=nome)
            else:
                if not arquivo.startswith(prefixo):
                    continue
                resto_arquivo = arquivo[len(prefixo) :]
                if "/" in resto_arquivo:
                    continue
                nome = resto_arquivo
                caminho_entrada = CaminhoRelativo(caminho_bruto=arquivo)

            entradas.append(
                EntradaArquivo(
                    nome=nome,
                    caminho_arquivo=caminho_entrada,
                    tamanho_bytes=tamanho,
                    eh_link_simbolico=False,
                    data_modificacao=datetime.now(UTC),
                )
            )

        return Diretorio(
            caminho_pasta=caminho_pasta,
            itens_filhos=tuple(entradas),
        )
