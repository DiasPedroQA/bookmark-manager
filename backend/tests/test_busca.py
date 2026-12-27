"""Testes da busca de arquivos em disco."""

from pathlib import Path

from src.aplicacao.buscar_arquivos import BuscarArquivos
from src.dominio.busca import CriterioDeBusca
from src.infraestrutura.localizador import LocalizadorLocal


def test_busca_com_criterio_padrao_deve_filtrar_por_favorito(tmp_path: Path) -> None:
    """O critério padrão ignora HTML que não é de favoritos."""
    (tmp_path / "favoritos.html").touch()
    (tmp_path / "contos.html").touch()

    resultado: list[str] = BuscarArquivos(LocalizadorLocal(tmp_path)).executar(CriterioDeBusca())

    assert resultado == [(tmp_path / "favoritos.html").as_posix()]
