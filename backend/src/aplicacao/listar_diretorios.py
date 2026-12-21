"""Casos de uso puros relacionados a arquivos."""

from dataclasses import dataclass

from src.dominio.sistema_arquivos import (
    CaminhoRelativo,
    Diretorio,
    EntradaArquivo,
    PortaSistemaArquivos,
)


@dataclass(frozen=True)
class InformacaoEntradaArquivo:
    """Entrada serializável de uma listagem."""

    nome: str
    caminho_relativo: str
    tamanho_bytes: int
    eh_pasta: bool
    eh_link_simbolico: bool
    data_modificacao_iso: str


@dataclass(frozen=True)
class ResultadoListagemDiretorio:
    """Resultado serializável de uma listagem."""

    caminho_pasta: str
    itens_filhos: tuple[InformacaoEntradaArquivo, ...]
    total: int


class ListarDiretorios:
    """Lista um diretório e aplica a ordenação de apresentação."""

    def __init__(self, porta_sistema_arquivos: PortaSistemaArquivos) -> None:
        """Recebe a porta de sistema de arquivos."""
        self._porta_sistema_arquivos: PortaSistemaArquivos = porta_sistema_arquivos

    def listar_diretorio(self, caminho_relativo: str) -> ResultadoListagemDiretorio:
        """Lista o diretório relativo à raiz configurada."""
        caminho_pasta = CaminhoRelativo(caminho_bruto=caminho_relativo)
        diretorio: Diretorio = self._porta_sistema_arquivos.listar_diretorio(caminho_pasta)
        entradas_ordenadas: list[EntradaArquivo] = sorted(
            diretorio.itens_filhos,
            key=lambda entrada: (
                not entrada.eh_pasta,
                entrada.nome.casefold(),
                entrada.nome,
            ),
        )
        itens: tuple[InformacaoEntradaArquivo, ...] = tuple(
            InformacaoEntradaArquivo(
                nome=entrada.nome,
                caminho_relativo=entrada.caminho_arquivo.caminho_bruto,
                tamanho_bytes=entrada.tamanho_bytes,
                eh_pasta=entrada.eh_pasta,
                eh_link_simbolico=entrada.eh_link_simbolico,
                data_modificacao_iso=entrada.data_modificacao.isoformat(),
            )
            for entrada in entradas_ordenadas
        )
        return ResultadoListagemDiretorio(
            caminho_pasta=diretorio.caminho_pasta.caminho_bruto,
            itens_filhos=itens,
            total=len(itens),
        )
