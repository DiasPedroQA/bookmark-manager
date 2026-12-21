"""Composição concreta das dependências da aplicação."""

from dataclasses import dataclass
from pathlib import Path

from src.aplicacao.listar_diretorios import ListarDiretorios
from src.aplicacao.operacoes_favoritos import (
    AtualizarFavorito,
    ExportarFavoritos,
    ImportarFavoritos,
    ListarFavoritos,
    ObterFavorito,
    RemoverFavorito,
)
from src.infraestrutura.configuracoes import (
    ConfiguracoesAplicacao,
    obter_configuracoes,
)
from src.infraestrutura.repositorio_favoritos_sqlite import (
    AdaptadorRepositorioFavoritosSQLite,
)
from src.infraestrutura.sistema_arquivos_pathlib import (
    AdaptadorSistemaArquivosPathlib,
    RaizSistemaArquivos,
)


@dataclass(frozen=True)
class DependenciasAplicacao:
    """Dependências compartilhadas pela aplicação."""

    configuracoes: ConfiguracoesAplicacao
    listar_diretorios: ListarDiretorios
    importar_favoritos: ImportarFavoritos
    exportar_favoritos: ExportarFavoritos
    listar_favoritos: ListarFavoritos
    obter_favorito: ObterFavorito
    atualizar_favorito: AtualizarFavorito
    remover_favorito: RemoverFavorito


def obter_dependencias(
    configuracoes: ConfiguracoesAplicacao | None = None,
) -> DependenciasAplicacao:
    """Cria e conecta os adapters concretos."""
    configuracoes_resolvidas: ConfiguracoesAplicacao = configuracoes or obter_configuracoes()

    raiz = RaizSistemaArquivos(raiz=Path(configuracoes_resolvidas.raiz_sistema_arquivos))
    raiz.preparar()
    sistema_arquivos = AdaptadorSistemaArquivosPathlib(raiz_sistema_arquivos=raiz)

    repositorio = AdaptadorRepositorioFavoritosSQLite(
        caminho=configuracoes_resolvidas.caminho_banco_favoritos
    )
    repositorio.preparar()

    return DependenciasAplicacao(
        configuracoes=configuracoes_resolvidas,
        listar_diretorios=ListarDiretorios(porta_sistema_arquivos=sistema_arquivos),
        importar_favoritos=ImportarFavoritos(repo=repositorio),
        exportar_favoritos=ExportarFavoritos(repo=repositorio),
        listar_favoritos=ListarFavoritos(repo=repositorio),
        obter_favorito=ObterFavorito(repo=repositorio),
        atualizar_favorito=AtualizarFavorito(repo=repositorio),
        remover_favorito=RemoverFavorito(repo=repositorio),
    )
