"""Configuração simples do logger raiz."""

import logging


def configurar_registros(nivel: str) -> None:
    """Configura o formato e o nível dos logs da aplicação."""
    logging.basicConfig(
        level=nivel,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
        force=True,
    )
