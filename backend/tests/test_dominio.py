"""Testes das regras de busca."""

import pytest

from src.dominio.busca import CriterioDeBusca


@pytest.mark.parametrize("termo", ["", "   "])
def test_criterio_com_termo_em_branco_deve_usar_os_termos_de_favoritos(termo: str) -> None:
    """Termo em branco mantém o filtro de favoritos."""
    criterio: CriterioDeBusca = CriterioDeBusca(termos=(termo,))

    assert criterio.termos == ("favorito", "bookmark")


@pytest.mark.parametrize("extensao", ["", "   "])
def test_criterio_com_extensao_em_branco_deve_usar_html(extensao: str) -> None:
    """Extensão em branco não pode trazer qualquer tipo de arquivo."""
    assert CriterioDeBusca(extensao=extensao).extensao == ".html"
