# backend/app/services/filesystem_service.py

"""Serviços de exploração do sistema de arquivos."""

from pathlib import Path

from backend.app.services.busca_arquivos.busca import buscar_arquivos
from backend.app.services.busca_arquivos.modelos import ConfiguracaoDeBusca, ResultadoDaBusca


def list_directories(path: str) -> list[Path]:
    """Lista diretórios contidos em um caminho."""
    return [item for item in Path(path).iterdir() if item.is_dir()]


def list_html_files(path: str) -> list[dict[str, str]]:
    """Lista arquivos HTML encontrados em um diretório.

    Delega a varredura para `busca_arquivos`, garantindo o mesmo tratamento
    de permissões, symlinks e casos de borda que o resto da aplicação usa.

    Args:
        path: Caminho do diretório.

    Returns:
        Lista de arquivos encontrados, cada um com `name` e `path`.
    """
    resultado: ResultadoDaBusca = buscar_arquivos(
        configuracao=ConfiguracaoDeBusca(
            pasta_raiz=Path(path),
            extensoes=".html",
            profundidade_maxima=0,
        )
    )
    return [
        {"name": arquivo.caminho.name, "path": str(arquivo.caminho)}
        for arquivo in resultado.arquivos_encontrados
    ]
