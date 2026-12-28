"""Testes da leitura do HTML de favoritos."""

from src.dominio.favorito import Favorito, ler_favoritos


def test_ler_favoritos_deve_trazer_titulo_url_data_e_pasta() -> None:
    """Um link dentro de pastas mantém o caminho completo."""
    conteudo_html: str = """
    <DL><p>
        <DT><H3>Trabalho</H3>
        <DL><p>
            <DT><H3>Docs</H3>
            <DL><p>
                <DT><A HREF="https://exemplo.com/a" ADD_DATE="1700000000">Guia</A>
            </DL><p>
        </DL><p>
    </DL><p>
    """

    assert ler_favoritos(conteudo_html) == [
        Favorito("Guia", "https://exemplo.com/a", ("Trabalho", "Docs"), "1700000000")
    ]


def test_link_depois_de_uma_pasta_nao_deve_herdar_o_nome_dela() -> None:
    """Fechar a pasta volta ao nível anterior."""
    conteudo_html: str = """
    <DL><p>
        <DT><H3>Lazer</H3>
        <DL><p><DT><A HREF="https://exemplo.com/1">Um</A></DL><p>
        <DT><A HREF="https://exemplo.com/2">Dois</A>
    </DL><p>
    """

    assert [favorito.pasta for favorito in ler_favoritos(conteudo_html)] == [("Lazer",), ()]


def test_favorito_sem_titulo_deve_usar_a_url() -> None:
    """A URL vira o título quando ele está vazio."""
    favoritos: list[Favorito] = ler_favoritos('<DL><DT><A HREF="https://exemplo.com"></A></DL>')

    assert favoritos[0].titulo == "https://exemplo.com"
