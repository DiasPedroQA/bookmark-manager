"""Adapter SQLite para o repositório de favoritos."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path

from src.dominio.modelo_favoritos import Favorito, FiltrosFavorito, Icone, PortaRepositorioFavoritos

ORDENACOES_SQL: dict[str, str] = {
    "data_desc": "data_adicao DESC, id_favorito DESC",
    "data_asc": "data_adicao ASC, id_favorito ASC",
    "titulo_asc": "LOWER(titulo) ASC, titulo ASC",
    "titulo_desc": "LOWER(titulo) DESC, titulo DESC",
    "url_asc": "LOWER(url) ASC",
    "url_desc": "LOWER(url) DESC",
    "pasta_asc": "caminho_da_pasta ASC, titulo ASC",
    "pasta_desc": "caminho_da_pasta DESC, titulo DESC",
}

_SCHEMA = """
CREATE TABLE IF NOT EXISTS favoritos (
    id_favorito               INTEGER PRIMARY KEY AUTOINCREMENT,
    titulo           TEXT NOT NULL,
    url              TEXT NOT NULL,
    url_canonica     TEXT UNIQUE,
    data_adicao      TEXT,
    modificado_em    TEXT,
    caminho_da_pasta TEXT NOT NULL DEFAULT '',
    etiquetas        TEXT NOT NULL DEFAULT '',
    icone_mime       TEXT,
    icone_dados      BLOB
);
"""


def _serializar_etiquetas(etiquetas: tuple[str, ...]) -> str:
    return "," + ",".join(etiquetas) + "," if etiquetas else ""


def _desserializar_etiquetas(valor: str) -> tuple[str, ...]:
    return tuple(p for p in valor.strip(",").split(",") if p) if valor else ()


def _serializar_caminho(caminho: tuple[str, ...]) -> str:
    return "/".join(caminho)


def _desserializar_caminho(valor: str) -> tuple[str, ...]:
    return tuple(p for p in valor.split("/") if p) if valor else ()


class AdaptadorRepositorioFavoritosSQLite(PortaRepositorioFavoritos):
    """Repositório SQLite; abre conexão por operação (seguro p/ concorrência)."""

    def __init__(self, caminho: Path) -> None:
        """Inicializa o repositório com o caminho do arquivo SQLite."""
        self._caminho: Path = caminho

    # ------------------------------------------------------------------ #
    # Infra
    # ------------------------------------------------------------------ #
    def preparar(self) -> None:
        """Cria o banco de dados e a tabela, se não existirem."""
        self._caminho.parent.mkdir(parents=True, exist_ok=True)
        with self._conexao() as con:
            con.executescript(_SCHEMA)

    @contextmanager
    def _conexao(self) -> Iterator[sqlite3.Connection]:
        """Abre uma conexão SQLite e garante commit/rollback e fechamento."""
        con: sqlite3.Connection = sqlite3.connect(self._caminho)
        con.row_factory = sqlite3.Row
        try:
            yield con
            con.commit()
        except Exception:
            con.rollback()
            raise
        finally:
            con.close()

    def _linha_para_favorito(self, linha: sqlite3.Row) -> Favorito:
        """Converte uma linha do banco em um objeto Favorito."""
        icone: Icone | None = None
        if linha["icone_mime"] is not None and linha["icone_dados"] is not None:
            icone = Icone(
                mime=str(linha["icone_mime"]),
                dados=bytes(linha["icone_dados"]),
            )
        return Favorito(
            id_favorito=linha["id_favorito"],
            titulo=linha["titulo"],
            url=linha["url"],
            data_adicao=linha["data_adicao"],
            modificado_em=linha["modificado_em"],
            caminho_da_pasta=_desserializar_caminho(linha["caminho_da_pasta"] or ""),
            etiquetas=_desserializar_etiquetas(linha["etiquetas"] or ""),
            icone=icone,
        )

    # ------------------------------------------------------------------ #
    # Porta
    # ------------------------------------------------------------------ #
    def salvar(self, favorito: Favorito) -> Favorito:
        """Salva um novo favorito e retorna o objeto com id_favorito preenchido."""
        with self._conexao() as con:
            cur: sqlite3.Cursor = con.execute(
                """
                INSERT INTO favoritos
                    (titulo, url, url_canonica, data_adicao, modificado_em,
                     caminho_da_pasta, etiquetas, icone_mime, icone_dados)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    favorito.titulo,
                    favorito.url,
                    favorito.url_canonica,
                    favorito.data_adicao,
                    favorito.modificado_em,
                    _serializar_caminho(caminho=favorito.caminho_da_pasta),
                    _serializar_etiquetas(etiquetas=favorito.etiquetas),
                    favorito.icone.mime if favorito.icone else None,
                    favorito.icone.dados if favorito.icone else None,
                ),
            )
            novo_id: int | None = cur.lastrowid
        return replace(favorito, id_favorito=novo_id)

    def obter(self, id_favorito: int) -> Favorito | None:
        """Obtém um favorito pelo id (id_favorito), ou None se não existir."""
        with self._conexao() as con:
            linha = con.execute(
                "SELECT * FROM favoritos WHERE id_favorito = ?", (id_favorito,)
            ).fetchone()
        return None if linha is None else self._linha_para_favorito(linha)

    def obter_por_url_canonica(
        self,
        url_canonica: str,
        *,
        ignorar_id: int | None = None,
    ) -> Favorito | None:
        """Obtém um favorito pelo URL canônica, ou None se não existir."""
        with self._conexao() as con:
            if ignorar_id is None:
                linha = con.execute(
                    "SELECT * FROM favoritos WHERE url_canonica = ?",
                    (url_canonica,),
                ).fetchone()
            else:
                linha = con.execute(
                    "SELECT * FROM favoritos WHERE url_canonica = ? AND id_favorito != ?",
                    (url_canonica, ignorar_id),
                ).fetchone()
        return None if linha is None else self._linha_para_favorito(linha)

    def listar(self, filtros: FiltrosFavorito) -> list[Favorito]:
        """Lista favoritos aplicando filtros, ordenação e paginação."""
        sql, params = self._montar_consulta(filtros, contar=False)
        with self._conexao() as con:
            linhas = con.execute(sql, params).fetchall()
        return [self._linha_para_favorito(linha) for linha in linhas]

    def contar(self, filtros: FiltrosFavorito) -> int:
        """Conta favoritos aplicando filtros."""
        sql, params = self._montar_consulta(filtros, contar=True)
        with self._conexao() as con:
            resultado = con.execute(sql, params).fetchone()
        return int(resultado[0]) if resultado else 0

    def atualizar(self, favorito: Favorito) -> Favorito | None:
        """Atualiza um favorito existente; retorna None se não encontrado."""
        if favorito.id_favorito is None:
            raise ValueError("Favorito sem id_favorito não pode ser atualizado")
        with self._conexao() as con:
            cur: sqlite3.Cursor = con.execute(
                """
                UPDATE favoritos
                SET titulo = ?, url = ?, url_canonica = ?, data_adicao = ?,
                    modificado_em = ?, caminho_da_pasta = ?, etiquetas = ?,
                    icone_mime = ?, icone_dados = ?
                WHERE id_favorito = ?
                """,
                (
                    favorito.titulo,
                    favorito.url,
                    favorito.url_canonica,
                    favorito.data_adicao,
                    favorito.modificado_em,
                    _serializar_caminho(caminho=favorito.caminho_da_pasta),
                    _serializar_etiquetas(etiquetas=favorito.etiquetas),
                    favorito.icone.mime if favorito.icone else None,
                    favorito.icone.dados if favorito.icone else None,
                    favorito.id_favorito,
                ),
            )
            afetadas: int = cur.rowcount
        return None if afetadas == 0 else favorito

    def remover(self, id_favorito: int) -> bool:
        """Remove um favorito pelo id; retorna True se removido, False se não encontrado."""
        with self._conexao() as con:
            cur: sqlite3.Cursor = con.execute(
                "DELETE FROM favoritos WHERE id_favorito = ?", (id_favorito,)
            )
            afetadas: int = cur.rowcount
        return afetadas > 0

    # ------------------------------------------------------------------ #
    # Montagem de SQL
    # ------------------------------------------------------------------ #
    def _montar_consulta(
        self, filtros: FiltrosFavorito, *, contar: bool
    ) -> tuple[str, list[object]]:
        clausulas: list[str] = []
        params: list[object] = []

        if filtros.texto:
            termo: str = f"%{filtros.texto}%"
            clausulas.append(
                "(titulo LIKE ? OR url LIKE ? OR etiquetas LIKE ? OR caminho_da_pasta LIKE ?)"
            )
            params.extend([termo, termo, termo, termo])

        if filtros.tag:
            clausulas.append("etiquetas LIKE ?")
            params.append(f"%,{filtros.tag},%")

        if filtros.pasta:
            clausulas.append("(caminho_da_pasta = ? OR caminho_da_pasta LIKE ?)")
            params.extend([filtros.pasta, f"{filtros.pasta}/%"])

        where: str = f" WHERE {' AND '.join(clausulas)}" if clausulas else ""

        if contar:
            return f"SELECT COUNT(*) FROM favoritos{where}", params

        ordenacao_sql: str = ORDENACOES_SQL[filtros.ordenacao]
        sql: str = f"SELECT * FROM favoritos{where} ORDER BY {ordenacao_sql}"

        if filtros.limite is not None or filtros.deslocamento:
            sql += " LIMIT ?"
            params.append(filtros.limite if filtros.limite is not None else -1)
        if filtros.deslocamento:
            sql += " OFFSET ?"
            params.append(filtros.deslocamento)

        return sql, params
