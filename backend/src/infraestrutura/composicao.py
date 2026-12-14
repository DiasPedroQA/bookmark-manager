"""Composição concreta das dependências da aplicação."""

from dataclasses import dataclass
from pathlib import Path

from src.aplicacao.arquivos import ListarDiretorios
from src.infraestrutura.arquivos import (
    AdaptadorSistemaArquivosPathlib,
    RaizSistemaArquivos,
)
from src.infraestrutura.configuracoes import (
    ConfiguracoesAplicacao,
    obter_configuracoes,
)


@dataclass(frozen=True)
class DependenciasAplicacao:
    """Dependências compartilhadas pela aplicação."""

    configuracoes: ConfiguracoesAplicacao
    listar_diretorios: ListarDiretorios


def obter_dependencias(
    configuracoes: ConfiguracoesAplicacao | None = None,
) -> DependenciasAplicacao:
    """Cria e conecta os adapters concretos."""
    configuracoes_resolvidas = configuracoes or obter_configuracoes()
    raiz = RaizSistemaArquivos(Path(configuracoes_resolvidas.raiz_sistema_arquivos))
    raiz.preparar()
    sistema_arquivos = AdaptadorSistemaArquivosPathlib(raiz)
    return DependenciasAplicacao(
        configuracoes=configuracoes_resolvidas,
        listar_diretorios=ListarDiretorios(sistema_arquivos),
    )
