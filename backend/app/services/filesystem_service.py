# backend/app/services/filesystem_service.py

"""Serviços de exploração do sistema de arquivos."""

from pathlib import Path


def list_directories(path: str) -> list[Path]:
    """
    Lista diretórios contidos em um caminho.
    """
    return [item for item in Path(path).iterdir() if item.is_dir()]



def list_html_files(path: str) -> list[dict[str, str]]:
    """
    Lista arquivos HTML encontrados
    em um diretório.

    Args:
        path:
            Caminho do diretório.

    Returns:
        Lista de arquivos encontrados.
    """

    directory = Path(path)

    if not directory.exists():
        raise FileNotFoundError(path)

    html_files: list[dict[str, str]] = []

    for file in directory.iterdir():
        if (
            file.is_file()
            and file.suffix.lower() == ".html"
        ):
            html_files.append(
                {
                    "name": file.name,
                    "path": str(file),
                }
            )

    return html_files
