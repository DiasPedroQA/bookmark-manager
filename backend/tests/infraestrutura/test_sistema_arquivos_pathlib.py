# pylint: disable=redefined-outer-name

"""Testes do adapter pathlib de sistema de arquivos."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.dominio.sistema_arquivos import (
    CaminhoEsperadoDiretorio,
    CaminhoInexistente,
    CaminhoRelativo,
    Diretorio,
    EntradaArquivo,
    LinkSimbolicoForaDaRaiz,
    TentativaDeSairDaRaiz,
)
from src.infraestrutura.sistema_arquivos_pathlib import (
    AdaptadorSistemaArquivosPathlib,
    RaizSistemaArquivos,
)


@pytest.fixture
def raiz(tmp_path: Path) -> RaizSistemaArquivos:
    """Raiz preparada em ``tmp_path``."""
    r = RaizSistemaArquivos(raiz=tmp_path)
    r.preparar()
    return r


@pytest.fixture
def adapter(
    raiz: RaizSistemaArquivos,
) -> AdaptadorSistemaArquivosPathlib:
    """Adapter apontando para a raiz do teste."""
    return AdaptadorSistemaArquivosPathlib(raiz_sistema_arquivos=raiz)


class TestRaizSistemaArquivos:
    """Comportamento de ``RaizSistemaArquivos``."""

    def test_cria_dir(self, tmp_path: Path) -> None:
        """``preparar`` cria o diretório se não existir."""
        alvo: Path = tmp_path / "data"
        RaizSistemaArquivos(raiz=alvo).preparar()
        assert alvo.is_dir()

    def test_rejeita_arquivo(self, tmp_path: Path) -> None:
        """Se o caminho já existe como arquivo, ``preparar`` levanta."""
        f: Path = tmp_path / "arquivo"
        f.write_bytes(b"x")
        with pytest.raises(CaminhoEsperadoDiretorio):
            RaizSistemaArquivos(raiz=f).preparar()

    def test_property_resolvida(self, tmp_path: Path) -> None:
        """``raiz`` retorna o caminho absoluto resolvido."""
        alvo: Path = tmp_path / "data"
        alvo.mkdir()
        r = RaizSistemaArquivos(raiz=alvo)
        assert r.raiz == str(alvo.resolve())


class TestListarDiretorio:
    """Listagem básica de diretórios."""

    def test_vazio(
        self,
        adapter: AdaptadorSistemaArquivosPathlib,
    ) -> None:
        """Diretório sem entradas devolve ``itens_filhos == ()``."""
        d: Diretorio = adapter.listar_diretorio(caminho_pasta=CaminhoRelativo(caminho_bruto="."))
        assert not d.itens_filhos

    def test_arquivo_e_pasta(
        self,
        adapter: AdaptadorSistemaArquivosPathlib,
        tmp_path: Path,
    ) -> None:
        """Arquivos e pastas são listados com metadados corretos."""
        (tmp_path / "arq.txt").write_bytes(b"12345")
        (tmp_path / "sub").mkdir()

        d: Diretorio = adapter.listar_diretorio(caminho_pasta=CaminhoRelativo(caminho_bruto="."))
        nomes: set[str] = {e.nome for e in d.itens_filhos}
        assert nomes == {"arq.txt", "sub"}

        arq: EntradaArquivo = next(e for e in d.itens_filhos if e.nome == "arq.txt")
        assert arq.eh_pasta is False
        assert arq.tamanho_bytes == 5
        assert arq.eh_link_simbolico is False
        assert arq.data_modificacao.tzinfo is not None

        sub: EntradaArquivo = next(e for e in d.itens_filhos if e.nome == "sub")
        assert sub.eh_pasta is True

    def test_caminho_relativo_calculado(
        self,
        adapter: AdaptadorSistemaArquivosPathlib,
        tmp_path: Path,
    ) -> None:
        """``caminho_arquivo`` é relativo à raiz."""
        (tmp_path / "sub").mkdir()
        (tmp_path / "sub" / "x.txt").write_bytes(b"x")

        d: Diretorio = adapter.listar_diretorio(caminho_pasta=CaminhoRelativo(caminho_bruto="sub"))
        item: EntradaArquivo = d.itens_filhos[0]
        assert item.caminho_arquivo.caminho_bruto == "sub/x.txt"


class TestIgnorarSufixosDb:
    """Sufixos de banco SQLite são excluídos da listagem."""

    @pytest.mark.parametrize(
        "sufixo",
        [".db", ".db-wal", ".db-journal", ".db-shm"],
    )
    def test_ignora_sufixos(
        self,
        adapter: AdaptadorSistemaArquivosPathlib,
        tmp_path: Path,
        sufixo: str,
    ) -> None:
        """Arquivos com sufixo de banco não aparecem na listagem."""
        (tmp_path / f"arquivo{sufixo}").write_bytes(b"x")
        (tmp_path / "arquivo.txt").write_bytes(b"x")

        d: Diretorio = adapter.listar_diretorio(caminho_pasta=CaminhoRelativo(caminho_bruto="."))
        nomes: set[str] = {e.nome for e in d.itens_filhos}
        assert nomes == {"arquivo.txt"}


class TestSymlinks:
    """Tratamento de links simbólicos."""

    def test_symlink_dentro_incluido(
        self,
        adapter: AdaptadorSistemaArquivosPathlib,
        tmp_path: Path,
    ) -> None:
        """Symlink cujo alvo está dentro da raiz é listado."""
        (tmp_path / "real.txt").write_bytes(b"abc")
        (tmp_path / "link.txt").symlink_to("real.txt")

        d: Diretorio = adapter.listar_diretorio(caminho_pasta=CaminhoRelativo(caminho_bruto="."))
        link: EntradaArquivo = next(e for e in d.itens_filhos if e.nome == "link.txt")
        assert link.eh_link_simbolico is True
        assert link.eh_pasta is False

    def test_symlink_fora_ignorado(
        self,
        adapter: AdaptadorSistemaArquivosPathlib,
        tmp_path: Path,
    ) -> None:
        """Symlink cujo alvo está fora da raiz é silenciosamente ignorado."""
        fora: Path = tmp_path.parent / "fora_link.txt"
        fora.write_bytes(b"x")
        (tmp_path / "link.txt").symlink_to(fora)

        d: Diretorio = adapter.listar_diretorio(caminho_pasta=CaminhoRelativo(caminho_bruto="."))
        nomes: set[str] = {e.nome for e in d.itens_filhos}
        assert "link.txt" not in nomes

    def test_listar_symlink_dir_para_fora(
        self,
        adapter: AdaptadorSistemaArquivosPathlib,
        tmp_path: Path,
    ) -> None:
        """Listar um symlink-dir que aponta para fora levanta ``LinkSimbolicoForaDaRaiz``."""
        fora: Path = tmp_path.parent / "fora_dir"
        fora.mkdir(exist_ok=True)
        (tmp_path / "link_dir").symlink_to(fora)

        with pytest.raises(expected_exception=LinkSimbolicoForaDaRaiz):
            adapter.listar_diretorio(caminho_pasta=CaminhoRelativo(caminho_bruto="link_dir"))


class TestErros:
    """Propagação de erros de domínio."""

    def test_caminho_inexistente(
        self,
        adapter: AdaptadorSistemaArquivosPathlib,
    ) -> None:
        """Diretório inexistente levanta ``CaminhoInexistente``."""
        with pytest.raises(expected_exception=CaminhoInexistente):
            adapter.listar_diretorio(caminho_pasta=CaminhoRelativo(caminho_bruto="naoexiste"))

    def test_caminho_eh_arquivo(
        self,
        adapter: AdaptadorSistemaArquivosPathlib,
        tmp_path: Path,
    ) -> None:
        """Listar um arquivo levanta ``CaminhoEsperadoDiretorio``."""
        (tmp_path / "a.txt").write_bytes(b"x")
        with pytest.raises(expected_exception=CaminhoEsperadoDiretorio):
            adapter.listar_diretorio(caminho_pasta=CaminhoRelativo(caminho_bruto="a.txt"))

    def test_tentativa_de_sair_da_raiz(
        self,
        adapter: AdaptadorSistemaArquivosPathlib,
    ) -> None:
        """``..`` no caminho levanta ``TentativaDeSairDaRaiz``."""
        with pytest.raises(expected_exception=TentativaDeSairDaRaiz):
            adapter.listar_diretorio(caminho_pasta=CaminhoRelativo(caminho_bruto="../fora"))
