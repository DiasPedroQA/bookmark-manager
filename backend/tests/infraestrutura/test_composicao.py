"""Testes de ``obter_dependencias``."""

from __future__ import annotations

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
from src.infraestrutura.composicao import DependenciasAplicacao, obter_dependencias
from src.infraestrutura.configuracoes import ConfiguracoesAplicacao


def _config(tmp_path: Path) -> ConfiguracoesAplicacao:
    """Configuração com raiz e banco isolados em ``tmp_path``."""
    return ConfiguracoesAplicacao.model_validate(
        {
            "raiz_sistema_arquivos": tmp_path / "data",
            "caminho_banco_favoritos": tmp_path / "fav.db",
        }
    )


class TestComposicao:
    """Wiring de dependências."""

    def test_cria_banco_e_raiz(
        self,
        tmp_path: Path,
    ) -> None:
        """``obter_dependencias`` prepara banco e raiz como efeito colateral."""
        c: ConfiguracoesAplicacao = _config(tmp_path)
        obter_dependencias(configuracoes=c)
        assert (tmp_path / "fav.db").is_file()
        assert (tmp_path / "data").is_dir()

    def test_wire_todos_os_casos_de_uso(
        self,
        tmp_path: Path,
    ) -> None:
        """Todos os 8 campos são instâncias do caso de uso esperado."""
        c: ConfiguracoesAplicacao = _config(tmp_path)
        deps: DependenciasAplicacao = obter_dependencias(configuracoes=c)

        assert deps.configuracoes is c
        assert isinstance(deps.listar_diretorios, ListarDiretorios)
        assert isinstance(deps.importar_favoritos, ImportarFavoritos)
        assert isinstance(deps.exportar_favoritos, ExportarFavoritos)
        assert isinstance(deps.listar_favoritos, ListarFavoritos)
        assert isinstance(deps.obter_favorito, ObterFavorito)
        assert isinstance(deps.atualizar_favorito, AtualizarFavorito)
        assert isinstance(deps.remover_favorito, RemoverFavorito)
