"""Testes dos endpoints HTTP da aplicação (adaptadores/api.py)."""

# pylint: disable=redefined-outer-name

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx import Response as HttpxResponse

from src.adaptadores.api import router_saude
from src.infraestrutura.aplicacao_web import iniciar_aplicacao
from src.infraestrutura.configuracoes import ConfiguracoesAplicacao

_LIMITE_PADRAO = 10 * 1024 * 1024
_ICONE_PNG_B64 = "UE5H"  # base64 de b"PNG"
_ICONE_SVG_URI = "data:image/svg+xml,<svg/>"


def _config(tmp_path: Path, **overrides: object) -> ConfiguracoesAplicacao:
    """Configuração isolada em ``tmp_path`` com eventuais sobrescritas."""
    dados: dict[str, object] = {
        "raiz_sistema_arquivos": tmp_path / "data",
        "caminho_banco_favoritos": tmp_path / "fav.db",
        "interface_usuario_ativada": False,
        "tamanho_maximo_upload": _LIMITE_PADRAO,
        **overrides,
    }
    return ConfiguracoesAplicacao.model_validate(dados)


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
    """``TestClient`` com banco e raiz isolados em ``tmp_path``."""
    app: FastAPI = iniciar_aplicacao(configuracoes=_config(tmp_path))
    with TestClient(app) as c:
        yield c


def _html(*entradas: str) -> bytes:
    """Monta um HTML Netscape mínimo com as entradas fornecidas."""
    return f"<DL><p>{''.join(entradas)}</DL><p>".encode()


def _html_pasta(pasta: str, *links: str) -> bytes:
    """HTML Netscape com os links dentro de uma pasta."""
    return (f"<DL><p><DT><H3>{pasta}</H3><DL><p>" + "".join(
        links) + "</DL><p></DL><p>").encode()


def _link(url: str, titulo: str = "A", **attrs: str) -> str:
    """Monta um ``<A>`` Netscape com atributos extras."""
    extra: str = " " + " ".join(f'{k}="{v}"' for k, v in attrs.items()) if attrs else ""
    return f'<DT><A HREF="{url}"{extra}>{titulo}</A>'


def _importar(
    client: TestClient,
    *links: str,
    nome: str = "f.html",
) -> HttpxResponse:
    """Envia um HTML de bookmarks ao endpoint de importação."""
    return client.post(
        "/api/bookmarks/importacao",
        files={"file": (nome, _html(*links), "text/html")},
    )


def _importar_ok(
    client: TestClient,
    *links: str,
    nome: str = "f.html",
) -> dict[str, Any]:
    """Como ``_importar``, mas exige 200 e devolve o JSON."""
    r: HttpxResponse = _importar(client, *links, nome=nome)
    assert r.status_code == 200, r.text
    return r.json()


def _importar_um(
    client: TestClient,
    url: str = "https://ex.com/a",
    titulo: str = "A",
) -> dict[str, Any]:
    """Importa um único favorito e devolve o schema criado."""
    body: dict[str, Any] = _importar_ok(client, _link(url, titulo))
    return body["bookmarks"][0]


class TestSaude:
    """Endpoints de saúde."""

    def test_backend_ok(self, client: TestClient) -> None:
        """``GET /backend_ok`` devolve ``{"status": "ok"}``."""
        r: HttpxResponse = client.get("/backend_ok")
        assert r.status_code == 200
        assert r.json() == {"status": "ok"}

    def test_frontend_ok_ui_desativada(self, client: TestClient) -> None:
        """Com UI desativada, ``ui_enabled`` é ``False``."""
        r: HttpxResponse = client.get("/frontend_ok")
        assert r.status_code == 200
        assert r.json() == {"status": "ok", "ui_enabled": False}

    def test_frontend_ok_ui_ativada(self, tmp_path: Path) -> None:
        """Com UI ativada, ``ui_enabled`` é ``True``."""
        app = FastAPI()
        app.state.configuracoes = _config(tmp_path, interface_usuario_ativada=True)
        app.include_router(router_saude)
        c = TestClient(app)
        r: HttpxResponse = c.get("/frontend_ok")
        assert r.json() == {"status": "ok", "ui_enabled": True}


class TestArquivosListagem:
    """``GET /api/v1/arquivos/listagem``."""

    URL = "/api/v1/arquivos/listagem"

    def _assert_erro(
        self,
        client: TestClient,
        path: str,
        status: int,
        error: str,
    ) -> None:
        """Faz o GET e verifica status + chave ``error``."""
        r: HttpxResponse = client.get(self.URL, params={"path": path})
        assert r.status_code == status
        assert r.json()["error"] == error

    def test_raiz_vazia(self, client: TestClient) -> None:
        """Diretório raiz vazio devolve listagem vazia."""
        r: HttpxResponse = client.get(self.URL)
        assert r.status_code == 200
        body: dict[str, Any] = r.json()
        assert body["itens_filhos"] == []
        assert body["total"] == 0
        assert body["caminho_pasta"] == "."

    def test_lista_arquivos_criados(self, client: TestClient, tmp_path: Path) -> None:
        """Arquivos e pastas criados aparecem na listagem."""
        raiz: Path = self._criar_raiz_com_arquivo(tmp_path, "a.txt", b"hi")
        (raiz / "sub").mkdir(exist_ok=True)

        r: HttpxResponse = client.get(self.URL)
        assert r.status_code == 200
        nomes: set[str] = {e["nome"] for e in r.json()["itens_filhos"]}
        assert {"a.txt", "sub"} <= nomes

    def test_filtra_db(self, client: TestClient, tmp_path: Path) -> None:
        """Sufixos de banco (``.db`` etc.) não aparecem."""
        raiz: Path = self._criar_raiz_com_arquivo(tmp_path, "fav.db", b"x")
        (raiz / "ok.txt").write_bytes(b"x")
        r: HttpxResponse = client.get(self.URL)
        nomes: set[str] = {e["nome"] for e in r.json()["itens_filhos"]}
        assert "fav.db" not in nomes
        assert "ok.txt" in nomes

    def _criar_raiz_com_arquivo(
        self,
        tmp_path: Path,
        nome: str,
        conteudo: bytes,
    ) -> Path:
        """Cria ``tmp_path/data`` com um arquivo de nome e conteúdo dados."""
        result: Path = tmp_path / "data"
        result.mkdir(exist_ok=True)
        (result / nome).write_bytes(conteudo)
        return result

    def test_caminho_inexistente(self, client: TestClient) -> None:
        """Diretório inexistente → 404 ``not_found``."""
        self._assert_erro(client, "naoexiste", 404, "not_found")

    def test_tentativa_de_sair_da_raiz(self, client: TestClient) -> None:
        """``..`` → 400 ``path_traversal``."""
        self._assert_erro(client, "../fora", 400, "path_traversal")

    def test_caminho_absoluto(self, client: TestClient) -> None:
        """Caminho absoluto → 400 ``invalid_path``."""
        self._assert_erro(client, "/etc", 400, "invalid_path")

    def test_caminho_eh_arquivo(self, client: TestClient, tmp_path: Path) -> None:
        """Listar um arquivo → 400 ``not_a_directory``."""
        (tmp_path / "data").mkdir(exist_ok=True)
        (tmp_path / "data" / "a.txt").write_bytes(b"x")
        self._assert_erro(client, "a.txt", 400, "not_a_directory")

    def test_symlink_para_fora(self, client: TestClient, tmp_path: Path) -> None:
        """Symlink-dir apontando para fora → 403 ``symlink_escape``."""
        (tmp_path / "data").mkdir(exist_ok=True)
        alvo: Path = tmp_path / "fora"
        alvo.mkdir()
        (tmp_path / "data" / "link").symlink_to(alvo)
        self._assert_erro(client, "link", 403, "symlink_escape")


class TestImportacao:
    """``POST /api/bookmarks/importacao``."""

    URL = "/api/bookmarks/importacao"

    def test_importa_um(self, client: TestClient) -> None:
        """HTML com 1 link → ``novos=1, mesclados=0``."""
        body: dict[str, Any] = _importar_ok(client, _link("https://ex.com/a", "A"))
        self._assert_contagens_importacao(body, quantidade=1)
        fav: dict[str, Any] = body["bookmarks"][0]
        assert fav["id"] > 0
        assert fav["titulo"] == "A"
        assert fav["url"] == "https://ex.com/a"
        assert fav["tem_icone"] is False

    def test_importa_varios(self, client: TestClient) -> None:
        """Vários links → ``novos`` igual ao número de links."""
        body: dict[str, Any] = _importar_ok(
            client,
            _link("https://ex.com/a", "A"),
            _link("https://ex.com/b", "B"),
        )
        assert body["novos"] == 2

    def test_extensao_invalida(self, client: TestClient) -> None:
        """Extensão não HTML → 400 com ``detail``."""
        r: HttpxResponse = client.post(
            self.URL,
            files={"file": ("f.txt", b"x", "text/plain")},
        )
        assert r.status_code == 400
        assert "detail" in r.json()

    def test_arquivo_vazio(self, client: TestClient) -> None:
        """Conteúdo vazio → 400."""
        r: HttpxResponse = client.post(
            self.URL,
            files={"file": ("f.html", b"", "text/html")},
        )
        assert r.status_code == 400

    def test_html_vazio_sem_links(self, client: TestClient) -> None:
        """HTML válido sem links → 200 com ``novos=0``."""
        body: dict[str, Any] = _importar_ok(client)
        self._assert_contagens_importacao(body, 0)

    def _assert_contagens_importacao(self, body: dict[str, Any], quantidade: int) -> None:
        """Verifica que ``novos == total == quantidade`` e ``mesclados == 0``."""
        assert body["novos"] == quantidade
        assert body["mesclados"] == 0
        assert body["total"] == quantidade

    def test_nao_utf8(self, client: TestClient) -> None:
        """Bytes não UTF-8 → 400."""
        r: HttpxResponse = client.post(
            self.URL,
            files={"file": ("f.html", b"\xff\xfe", "text/html")},
        )
        assert r.status_code == 400

    def test_acima_do_limite(self, tmp_path: Path) -> None:
        """Upload maior que ``MAX_UPLOAD_BYTES`` → 413."""
        cfg: ConfiguracoesAplicacao = _config(tmp_path, tamanho_maximo_upload=100)
        app: FastAPI = iniciar_aplicacao(configuracoes=cfg)
        with TestClient(app) as c:
            r: HttpxResponse = c.post(
                self.URL,
                files={
                    "file": (
                        "f.html",
                        b"a" * 200,
                        "text/html",
                    )
                },
            )
        assert r.status_code == 413

    def test_dedup_mesmo_arquivo(self, client: TestClient) -> None:
        """Duas URLs iguais no HTML → ``novos=1, mesclados=1``."""
        body: dict[str, Any] = _importar_ok(
            client,
            _link("https://ex.com/a", "A1"),
            _link("https://ex.com/a", "A2", TAGS="tag1"),
        )
        assert body["novos"] == 1
        assert body["mesclados"] == 1

    def test_dedup_contra_existente(self, client: TestClient) -> None:
        """Segundo import com mesma URL → ``novos=0, mesclados=1``."""
        _importar_um(client, "https://ex.com/a", "Old")
        body: dict[str, Any] = _importar_ok(client, _link("https://ex.com/a", "New", TAGS="t"))
        assert body["novos"] == 0
        assert body["mesclados"] == 1

    def test_url_malformada_sem_dedup(self, client: TestClient) -> None:
        """URLs malformadas coexistem sem mesclagem."""
        body: dict[str, Any] = _importar_ok(
            client,
            _link("javascript:void(0)", "A1"),
            _link("javascript:void(0)", "A2"),
        )
        assert body["novos"] == 2
        assert body["mesclados"] == 0

    def test_preserva_icone(self, client: TestClient) -> None:
        """ICON base64 aparece como ``tem_icone=True``."""
        body: dict[str, Any] = _importar_ok(
            client,
            _link(
                "https://ex.com/a",
                "A",
                ICON=f"data:image/png;base64,{_ICONE_PNG_B64}",
            ),
        )
        assert body["bookmarks"][0]["tem_icone"] is True


class TestListagemFavoritos:
    """``GET /api/bookmarks``."""

    URL = "/api/bookmarks"

    def test_vazio(self, client: TestClient) -> None:
        """Sem favoritos → ``{"itens": [], "total": 0}``."""
        r: HttpxResponse = client.get(self.URL)
        assert r.status_code == 200
        assert r.json() == {"itens": [], "total": 0}

    def test_lista(self, client: TestClient) -> None:
        """Lista favoritos importados."""
        _importar_um(client, "https://ex.com/a", "A")
        _importar_um(client, "https://ex.com/b", "B")
        body: dict[str, Any] = client.get(self.URL).json()
        assert body["total"] == 2
        assert len(body["itens"]) == 2

    def test_filtro_q(self, client: TestClient) -> None:
        """Filtro ``q`` casa no título."""
        _importar_um(client, "https://ex.com/a", "banana")
        _importar_um(client, "https://ex.com/b", "maçã")
        body: dict[str, Any] = client.get(self.URL, params={"q": "ban"}).json()
        assert [f["titulo"] for f in body["itens"]] == ["banana"]

    def test_filtro_tag(self, client: TestClient) -> None:
        """Filtro ``tag`` casa em etiquetas."""
        _importar(client, _link("https://ex.com/a", "A", TAGS="t1"))
        _importar(client, _link("https://ex.com/b", "B", TAGS="t2"))
        body: dict[str, Any] = client.get(self.URL, params={"tag": "t1"}).json()
        assert body["total"] == 1

    def test_filtro_pasta(self, client: TestClient) -> None:
        """Filtro ``pasta`` casa exatamente o caminho."""
        client.post(
            "/api/bookmarks/importacao",
            files={
                "file": (
                    "f.html",
                    _html_pasta("P", _link("https://ex.com/a", "A")),
                    "text/html",
                )
            },
        )
        client.post(
            "/api/bookmarks/importacao",
            files={
                "file": (
                    "g.html",
                    _html_pasta("Q", _link("https://ex.com/b", "B")),
                    "text/html",
                )
            },
        )
        body: dict[str, Any] = client.get(self.URL, params={"pasta": "P"}).json()
        assert body["total"] == 1

    def test_ordenacao(self, client: TestClient) -> None:
        """``ordenacao=titulo_asc`` ordena por título."""
        _importar_um(client, "https://ex.com/1", "Zebra")
        _importar_um(client, "https://ex.com/2", "abelha")
        body: dict[str, Any] = client.get(self.URL, params={"ordenacao": "titulo_asc"}).json()
        assert [f["titulo"] for f in body["itens"]] == [
            "abelha",
            "Zebra",
        ]

    def test_paginacao(self, client: TestClient) -> None:
        """``limite`` corta ``itens`` mas não altera ``total``."""
        for i in range(5):
            _importar_um(client, f"https://ex.com/{i}", f"t{i}")
        body: dict[str, Any] = client.get(self.URL, params={"limite": 2}).json()
        assert len(body["itens"]) == 2
        assert body["total"] == 5

    def test_ordenacao_invalida(self, client: TestClient) -> None:
        """Ordenação desconhecida → 400."""
        r: HttpxResponse = client.get(self.URL, params={"ordenacao": "xyz"})
        assert r.status_code == 400

    def test_limite_negativo(self, client: TestClient) -> None:
        """``limite < 0`` → 422 (validação do Query)."""
        r: HttpxResponse = client.get(self.URL, params={"limite": -1})
        assert r.status_code == 422


class TestObterFavorito:
    """``GET /api/bookmarks/{id}``."""

    def test_encontrado(self, client: TestClient) -> None:
        """Id existente devolve o schema do favorito."""
        fav: dict[str, Any] = _importar_um(client, "https://ex.com/a", "A")
        r: HttpxResponse = client.get(f"/api/bookmarks/{fav['id']}")
        assert r.status_code == 200
        assert r.json()["titulo"] == "A"

    def test_inexistente(self, client: TestClient) -> None:
        """Id inexistente → 404."""
        r: HttpxResponse = client.get("/api/bookmarks/999")
        assert r.status_code == 404


class TestAtualizarFavorito:
    """``PATCH /api/bookmarks/{id}``."""

    def test_atualiza_titulo(self, client: TestClient) -> None:
        """PATCH com ``titulo`` altera só o título."""
        fav: dict[str, Any] = _importar_um(client, "https://ex.com/a", "Antigo")
        r: HttpxResponse = client.patch(
            f"/api/bookmarks/{fav['id']}",
            json={"titulo": "Novo"},
        )
        assert r.status_code == 200
        assert r.json()["titulo"] == "Novo"
        assert r.json()["url"] == "https://ex.com/a"

    def test_inexistente(self, client: TestClient) -> None:
        """PATCH em id inexistente → 404 ``favorito_not_found``."""
        r: HttpxResponse = client.patch("/api/bookmarks/999", json={"titulo": "X"})
        assert r.status_code == 404
        assert r.json()["error"] == "favorito_not_found"

    def test_colisao_url(self, client: TestClient) -> None:
        """PATCH com URL de outro favorito → 409."""
        a: dict[str, Any] = _importar_um(client, "https://ex.com/a", "A")
        b: dict[str, Any] = _importar_um(client, "https://ex.com/b", "B")
        r: HttpxResponse = client.patch(
            f"/api/bookmarks/{b['id']}",
            json={"url": "https://ex.com/a"},
        )
        assert r.status_code == 409
        body: dict[str, Any] = r.json()
        assert body["error"] == "url_already_exists"
        assert body["conflito_com"] == a["id"]

    def test_mesma_url_ok(self, client: TestClient) -> None:
        """PATCH mantendo a própria URL não colide."""
        a: dict[str, Any] = _importar_um(client, "https://ex.com/a", "A")
        r: HttpxResponse = client.patch(
            f"/api/bookmarks/{a['id']}",
            json={"url": "https://ex.com/a", "titulo": "A2"},
        )
        assert r.status_code == 200
        assert r.json()["titulo"] == "A2"

    def test_limpa_etiquetas(self, client: TestClient) -> None:
        """``etiquetas=[]`` esvazia as etiquetas."""
        body: dict[str, Any] = _importar_ok(
            client,
            _link("https://ex.com/a", "A", TAGS="t1,t2"),
        )
        fav: dict[str, Any] = body["bookmarks"][0]
        assert fav["etiquetas"] == ["t1", "t2"]
        r2: HttpxResponse = client.patch(
            f"/api/bookmarks/{fav['id']}",
            json={"etiquetas": []},
        )
        assert r2.json()["etiquetas"] == []

    def test_payload_vazio(self, client: TestClient) -> None:
        """PATCH com payload vazio não altera nada."""
        fav: dict[str, Any] = _importar_um(client, "https://ex.com/a", "A")
        r: HttpxResponse = client.patch(f"/api/bookmarks/{fav['id']}", json={})
        assert r.status_code == 200
        assert r.json()["titulo"] == "A"


class TestRemoverFavorito:
    """``DELETE /api/bookmarks/{id}``."""

    def test_ok(self, client: TestClient) -> None:
        """DELETE em id existente → 204; GET depois → 404."""
        fav: dict[str, Any] = _importar_um(client)
        r: HttpxResponse = client.delete(f"/api/bookmarks/{fav['id']}")
        assert r.status_code == 204
        r2: HttpxResponse = client.get(f"/api/bookmarks/{fav['id']}")
        assert r2.status_code == 404

    def test_inexistente(self, client: TestClient) -> None:
        """DELETE em id inexistente → 404."""
        r: HttpxResponse = client.delete("/api/bookmarks/999")
        assert r.status_code == 404


class TestIcone:
    """``GET /api/bookmarks/{id}/icone``."""

    def test_retorna_bytes_png(self, client: TestClient) -> None:
        """Favorito com ícone PNG devolve bytes com ``image/png``."""
        body: dict[str, Any] = _importar_ok(
            client,
            _link(
                "https://ex.com/a",
                "A",
                ICON=f"data:image/png;base64,{_ICONE_PNG_B64}",
            ),
        )
        self._assert_icone_favorito(body, client, "image/png", b"PNG")

    def test_retorna_bytes_svg(self, client: TestClient) -> None:
        """Ícone SVG sem base64 decodifica corretamente."""
        body: dict[str, Any] = _importar_ok(
            client,
            _link(
                "https://ex.com/a",
                "A",
                ICON=_ICONE_SVG_URI,
            ),
        )
        self._assert_icone_favorito(body, client, "image/svg+xml", b"<svg/>")

    def _assert_icone_favorito(
        self,
        body: dict[str, Any],
        client: TestClient,
        content_type: str,
        conteudo: bytes,
    ) -> None:
        """Busca o ícone do primeiro bookmark e verifica tipo e conteúdo."""
        fav = body["bookmarks"][0]
        r = client.get(f"/api/bookmarks/{fav['id']}/icone")
        assert r.status_code == 200
        assert str(r.headers["content-type"]).startswith(content_type)
        assert r.content == conteudo

    def test_sem_icone(self, client: TestClient) -> None:
        """Favorito sem ícone → 404."""
        fav: dict[str, Any] = _importar_um(client)
        r: HttpxResponse = client.get(f"/api/bookmarks/{fav['id']}/icone")
        assert r.status_code == 404

    def test_id_inexistente(self, client: TestClient) -> None:
        """Id inexistente → 404."""
        r: HttpxResponse = client.get("/api/bookmarks/999/icone")
        assert r.status_code == 404


class TestExportacao:
    """``GET /api/bookmarks/exportacao``."""

    URL = "/api/bookmarks/exportacao"

    def _exportar(self, client: TestClient, **params: str) -> HttpxResponse:
        """Importa um favorito e chama o endpoint de exportação."""
        _importar_um(client, "https://ex.com/a", "A")
        return client.get(self.URL, params=params)

    def test_json_default(self, client: TestClient) -> None:
        """Sem ``format`` → JSON."""
        r: HttpxResponse = self._exportar(client)
        assert r.status_code == 200
        assert str(r.headers["content-type"]).startswith("application/json")
        data: list[dict[str, Any]] = r.json()
        assert len(data) == 1
        assert data[0]["title"] == "A"

    def test_csv(self, client: TestClient) -> None:
        """``format=csv`` → CSV."""
        self._assert_exportacao(
            client, file_format="csv",
            content_type="text/csv",
            trecho="title,url,data_adicao,folder_path")

    def test_markdown(self, client: TestClient) -> None:
        """``format=markdown`` → Markdown."""
        self._assert_exportacao(
            client, file_format="markdown",
            content_type="text/markdown",
            trecho="# Favoritos Exportados")

    def _assert_exportacao(
        self,
        client: TestClient,
        file_format: str,
        content_type: str,
        trecho: str,
    ) -> None:
        """Exporta no formato dado e verifica ``content-type`` e trecho."""
        r: HttpxResponse = self._exportar(client, format=file_format)
        assert r.status_code == 200
        assert str(r.headers["content-type"]).startswith(content_type)
        assert trecho in r.text

    def test_md_alias(self, client: TestClient) -> None:
        """``format=md`` é tratado como Markdown."""
        r: HttpxResponse = self._exportar(client, format="md")
        assert r.headers["content-type"].startswith("text/markdown")

    def test_formato_invalido(self, client: TestClient) -> None:
        """Formato não suportado → 400. CORRIGIR = tá vindo 200 em vez de 400."""
        r: HttpxResponse = client.get(self.URL, params={"format": "xml"})
        assert r.status_code == 400

    def test_filtros_aplicados(self, client: TestClient) -> None:
        """Filtros de query são aplicados antes de exportar."""
        _importar_um(client, "https://ex.com/a", "banana")
        _importar_um(client, "https://ex.com/b", "maçã")
        r: HttpxResponse = client.get(
            self.URL,
            params={"format": "json", "q": "ban"},
        )
        assert len(r.json()) == 1
