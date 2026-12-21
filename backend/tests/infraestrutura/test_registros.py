"""Testes de ``configurar_registros``."""

from __future__ import annotations

import logging

from src.infraestrutura.registros import configurar_registros


class TestConfigurarRegistros:
    """Nível do logger raiz."""

    def test_define_debug(self) -> None:
        """``configurar_registros('DEBUG')`` ajusta o nível do logger raiz."""
        configurar_registros("DEBUG")
        assert logging.getLogger().level == logging.DEBUG

    def test_define_info(self) -> None:
        """``configurar_registros('INFO')`` ajusta o nível do logger raiz."""
        configurar_registros("INFO")
        assert logging.getLogger().level == logging.INFO
