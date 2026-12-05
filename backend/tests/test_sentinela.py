"""Sentinela temporária: prova que o CI do backend executa o pytest."""


def test_sentinela_deve_falhar() -> None:
    """Falha de propósito; será apagada quando o CI provar que roda."""
    assert False  # noqa: B011, S101
