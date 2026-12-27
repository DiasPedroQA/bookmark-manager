"""Critério de busca de arquivos pelo nome."""

from dataclasses import dataclass


@dataclass(frozen=True)
class CriterioDeBusca:
    """Filtros de uma busca. Os valores são normalizados na criação."""

    extensao: str = ".html"
    termos: tuple[str, ...] = ("favorito", "bookmark")
    profundidade_maxima: int = 10

    def __post_init__(self) -> None:
        """Normaliza extensão e termos e valida a profundidade."""
        if self.profundidade_maxima < 0:
            raise ValueError("A profundidade máxima não pode ser negativa.")
        extensao: str = self.extensao.strip().lower()
        if extensao and not extensao.startswith("."):
            extensao = f".{extensao}"
        termos: tuple[str, ...] = tuple(t.strip().lower() for t in self.termos if t.strip())
        object.__setattr__(self, "extensao", extensao)
        object.__setattr__(self, "termos", termos)

    def corresponde(self, nome: str) -> bool:
        """Exige a extensão e, se houver termos, pelo menos um deles."""
        nome = nome.lower()
        if not nome.endswith(self.extensao):
            return False
        return not self.termos or any(termo in nome for termo in self.termos)
