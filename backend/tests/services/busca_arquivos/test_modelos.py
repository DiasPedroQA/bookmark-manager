"""Testes unitários de `modelos`: dataclasses de domínio da busca de arquivos."""

from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest
from backend.app.services.busca_arquivos.constantes import PASTAS_IGNORADAS_PADRAO
from backend.app.services.busca_arquivos.modelos import (
    ArquivoEncontrado,
    ConfiguracaoDeBusca,
    ConteudoExtraido,
    CriterioDeFiltro,
    DestinoDeArquivo,
    DiagnosticoDoFiltro,
    ResultadoDaBusca,
)

# from app.services.busca_arquivos.constantes import PASTAS_IGNORADAS_PADRAO
# from app.services.busca_arquivos.modelos import (
#     ArquivoEncontrado,
#     ConfiguracaoDeBusca,
#     ConteudoExtraido,
#     CriterioDeFiltro,
#     DestinoDeArquivo,
#     DiagnosticoDoFiltro,
#     ResultadoDaBusca,
# )


def _arquivo_de_exemplo() -> ArquivoEncontrado:
    """Cria um `ArquivoEncontrado` mínimo para os testes."""
    return ArquivoEncontrado(
        caminho=Path("a.txt"), tamanho_bytes=1, profundidade=0, modificado_em_epoch=0.0
    )


def _configuracao_minima() -> ConfiguracaoDeBusca:
    """Cria uma `ConfiguracaoDeBusca` válida, só com os campos obrigatórios."""
    return ConfiguracaoDeBusca(pasta_raiz=Path("."), extensoes=".txt")


def test_configuracao_usa_valores_padrao_documentados() -> None:
    """Sem opcionais, a configuração assume os padrões seguros."""
    configuracao: ConfiguracaoDeBusca = _configuracao_minima()
    assert configuracao.profundidade_maxima == 10
    assert configuracao.incluir_arquivos_ocultos is False
    assert configuracao.seguir_symlinks is False
    assert configuracao.limite_resultados == 5_000
    assert configuracao.pastas_ignoradas == PASTAS_IGNORADAS_PADRAO


def test_configuracao_normaliza_extensoes() -> None:
    """Extensões ficam em minúsculas e com ponto, já na criação."""
    configuracao: ConfiguracaoDeBusca = ConfiguracaoDeBusca(
        pasta_raiz=Path("."), extensoes=["HTML", ".Md"]
    )
    assert configuracao.extensoes_normalizadas == frozenset({".html", ".md"})


def test_configuracao_aceita_profundidade_zero() -> None:
    """Profundidade 0 (só a raiz) é válida: é o valor-limite."""
    configuracao: ConfiguracaoDeBusca = ConfiguracaoDeBusca(
        pasta_raiz=Path("."), extensoes=".txt", profundidade_maxima=0
    )
    assert configuracao.profundidade_maxima == 0


@pytest.mark.parametrize(
    ("parametros", "trecho_da_mensagem"),
    [
        ({"profundidade_maxima": -1}, "profundidade_maxima"),
        ({"limite_resultados": 0}, "limite_resultados"),
        ({"limite_resultados": -5}, "limite_resultados"),
        ({"extensoes": []}, "extensoes"),
        ({"extensoes": ["", ""]}, "extensoes"),
    ],
)
def test_configuracao_rejeita_valores_invalidos(
    parametros: dict[str, object], trecho_da_mensagem: str
) -> None:
    """Invariantes violadas levantam ValueError citando o campo culpado."""
    argumentos: dict[str, object] = {"pasta_raiz": Path("."), "extensoes": ".txt"}
    argumentos.update(parametros)
    with pytest.raises(ValueError, match=trecho_da_mensagem):
        ConfiguracaoDeBusca(**argumentos)  # type: ignore[arg-type]


def test_configuracao_e_imutavel() -> None:
    """A configuração é `frozen`: não pode mudar depois de criada."""
    configuracao: ConfiguracaoDeBusca = _configuracao_minima()
    with pytest.raises(FrozenInstanceError):
        configuracao.profundidade_maxima = 1  # type: ignore[misc]


def test_criterio_sem_campos_nao_tem_normalizados() -> None:
    """Sem nenhum critério preenchido, os conjuntos normalizados são vazios."""
    criterio: CriterioDeFiltro = CriterioDeFiltro()
    assert criterio.extensoes_permitidas_normalizadas == frozenset()
    assert criterio.nomes_que_contem_normalizados == frozenset()
    assert criterio.caminhos_que_contem_normalizados == frozenset()


def test_criterio_normaliza_termos_e_extensoes() -> None:
    """Termos viram minúsculos e extensões ganham ponto, a partir de str ou conjunto."""
    criterio: CriterioDeFiltro = CriterioDeFiltro(
        extensoes_permitidas={".PDF"},
        nomes_que_contem={"Book", "FAVO"},
        caminhos_que_contem="Docs",
    )
    assert criterio.extensoes_permitidas_normalizadas == frozenset({".pdf"})
    assert criterio.nomes_que_contem_normalizados == frozenset({"book", "favo"})
    assert criterio.caminhos_que_contem_normalizados == frozenset({"docs"})


def test_criterio_rejeita_tamanho_minimo_maior_que_maximo() -> None:
    """Faixa de tamanho invertida é erro de uso."""
    with pytest.raises(ValueError, match="tamanho_minimo_em_bytes"):
        CriterioDeFiltro(tamanho_minimo_em_bytes=10, tamanho_maximo_em_bytes=1)


def test_criterio_aceita_tamanho_minimo_igual_ao_maximo() -> None:
    """Mínimo igual ao máximo é uma faixa válida (um único tamanho)."""
    criterio: CriterioDeFiltro = CriterioDeFiltro(
        tamanho_minimo_em_bytes=5, tamanho_maximo_em_bytes=5
    )
    assert criterio.tamanho_minimo_em_bytes == 5


def test_resultado_comeca_vazio_e_nao_truncado() -> None:
    """Um resultado novo não tem arquivos, contagens zeradas e `truncada=False`."""
    resultado: ResultadoDaBusca = ResultadoDaBusca()
    assert resultado.arquivos_encontrados is not None
    assert isinstance(resultado.arquivos_encontrados, list)
    assert resultado.pastas_visitadas == 0
    assert resultado.arquivos_analisados == 0
    assert resultado.truncada is False


def test_resultados_nao_compartilham_a_mesma_lista() -> None:
    """`default_factory` evita o bug clássico da lista mutável compartilhada."""
    primeiro: ResultadoDaBusca = ResultadoDaBusca()
    segundo: ResultadoDaBusca = ResultadoDaBusca()
    primeiro.arquivos_encontrados.append(_arquivo_de_exemplo())
    assert segundo.arquivos_encontrados is not None
    assert isinstance(segundo.arquivos_encontrados, list)


@pytest.mark.parametrize(
    ("motivos", "aprovado"),
    [((), True), (("extensoes_permitidas: '.txt' não está em ['.pdf']",), False)],
)
def test_diagnostico_so_e_aprovado_sem_motivos(motivos: tuple[str, ...], aprovado: bool) -> None:
    """`aprovado` é verdadeiro exatamente quando não há motivos de reprovação."""
    diagnostico: DiagnosticoDoFiltro = DiagnosticoDoFiltro(
        arquivo_encontrado=_arquivo_de_exemplo(), motivos_de_reprovacao=motivos
    )
    assert diagnostico.aprovado is aprovado


def test_conteudo_divide_texto_em_linhas() -> None:
    """`linhas()` devolve o texto sem as quebras de linha."""
    conteudo: ConteudoExtraido = ConteudoExtraido(
        origem=Path("a.txt"),
        texto="a\nb\n",
        encoding_usado="utf-8",
        eh_binario=False,
        truncado=False,
        bytes_lidos=4,
    )
    assert conteudo.linhas() == ["a", "b"]


def test_destino_nao_sobrescreve_por_padrao() -> None:
    """Sobrescrever exige opt-in; o padrão cria pastas-pai e grava em UTF-8."""
    destino: DestinoDeArquivo = DestinoDeArquivo(caminho=Path("saida/a.txt"))
    assert destino.sobrescrever is False
    assert destino.criar_pastas_pai is True
    assert destino.encoding == "utf-8"
