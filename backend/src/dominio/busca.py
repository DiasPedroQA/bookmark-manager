"""Critério de busca de arquivos pelo nome."""

from dataclasses import dataclass

TERMOS_PADRAO: tuple[str, ...] = ("favorito", "bookmark")


@dataclass(frozen=True)
class CriterioDeBusca:
    """Filtros de uma busca. Os valores são normalizados na criação."""

    extensao: str = ".html"
    termos: tuple[str, ...] = TERMOS_PADRAO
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
        object.__setattr__(self, "termos", termos or TERMOS_PADRAO)

    def corresponde(self, nome: str) -> bool:
        """Exige a extensão e pelo menos um dos termos."""
        nome = nome.lower()
        if not nome.endswith(self.extensao):
            return False
        return any(termo in nome for termo in self.termos)
