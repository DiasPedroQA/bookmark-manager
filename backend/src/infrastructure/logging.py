"""Configuração simples do logger raiz."""

import logging


def configure_logging(level: str) -> None:
    """Configura o formato e o nível dos logs da aplicação."""
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
        force=True,
    )
