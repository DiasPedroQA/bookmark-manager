"""Garante a paridade entre as ordenações do domínio e as consultas SQL."""

from src.dominio.modelo_favoritos import ORDENACOES_VALIDAS
from src.infraestrutura.repositorio_favoritos_sqlite import ORDENACOES_SQL


def test_ordenacoes_sql_cobrem_exatamente_as_ordenacoes_validas() -> None:
    """Toda ordenação aceita pelo domínio tem SQL, e nenhum SQL fica órfão."""
    ordenacoes_sql: set[str] = set(ORDENACOES_SQL)
    sem_sql: set[str] = set(ORDENACOES_VALIDAS) - ordenacoes_sql
    sql_orfao: set[str] = ordenacoes_sql - set(ORDENACOES_VALIDAS)
    assert not sem_sql, f"Ordenações válidas sem SQL: {sorted(sem_sql)}"
    assert not sql_orfao, f"SQL sem ordenação válida no domínio: {sorted(sql_orfao)}"
