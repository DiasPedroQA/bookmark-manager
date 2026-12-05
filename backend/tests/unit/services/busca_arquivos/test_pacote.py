"""Teste de fumaça do pacote busca_arquivos."""

import app.services.busca_arquivos as pacote


def test_pacote_e_importavel_e_documentado() -> None:
    """O pacote importa sem efeitos colaterais e tem docstring."""
    assert pacote.__doc__
