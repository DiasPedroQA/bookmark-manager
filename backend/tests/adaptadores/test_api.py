"""Testes dos endpoints HTTP da aplicação (adaptadores/api.py)."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.adaptadores.api import router_saude
from src.infraestrutura.aplicacao_web import iniciar_aplicacao
from src.infraestrutura.configuracoes import ConfiguracoesAplicacao

_LIMITE_PADRAO = 10 * 1024 * 1024
_ICONE_PNG_B64 = "UE5H"  # base64 de b"PNG"
_ICONE_SVG_URI = "data:image/svg+xml,<svg/>"


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def _config(tmp_path: Path, **overrides: object) -> ConfiguracoesAplicacao:
    """Configuração isolada em ``tmp_path`` com eventuais sobrescritas."""
    base: dict[str, object] = {
        "raiz_sistema_arquivos": tmp_path / "data",
        "caminho_banco_favoritos": tmp_path / "fav.db",
        "interface_usuario_ativada": False,
        "tamanho_maximo_upload": _LIMITE_PADRAO,
    }
    base.update(overrides)
    return ConfiguracoesAplicacao(**base)  # type: ignore[arg-type]


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
    """``TestClient`` com banco e raiz isolados em ``tmp_path``."""
    app = iniciar_aplicacao(configuracoes=_config(tmp_path))
    with TestClient(app) as c:
        yield c


def _html(*entradas: str) -> bytes:
    """Monta um HTML Netscape mínimo com as entradas fornecidas."""
    return f"<DL><p>{''.join(entradas)}</DL><p>".encode()


def _html_pasta(pasta: str, *links: str) -> bytes:
    """HTML Netscape com os links dentro de uma pasta."""
    return (f"<DL><p><DT><H3>{pasta}</H3><DL><p>" + "".join(links) + "</DL><p></DL><p>").encode()


def _link(url: str, titulo: str = "A", **attrs: str) -> str:
    """Monta um ``<A>`` Netscape com atributos extras."""
    if attrs:
        extra = " ".join(f'{k}="{v}"' for k, v in attrs.items())
        suf = f" {extra}"
    else:
        suf = ""
    return f'<DT><A HREF="{url}"{suf}>{titulo}</A>'


def _importar(
    client: TestClient,
    *links: str,
    nome: str = "f.html",
) -> object:
    """Envia um HTML de bookmarks ao endpoint de importação."""
    return client.post(
        "/api/bookmarks/importacao",
        files={"file": (nome, _html(*links), "text/html")},
    )


def _importar_um(
    client: TestClient,
    url: str = "https://ex.com/a",
    titulo: str = "A",
) -> dict:
    """Importa um único favorito e devolve o schema criado."""
    r = client.post(
        "/api/bookmarks/importacao",
        files={"file": ("f.html", _html(_link(url, titulo)), "text/html")},
    )
    assert r.status_code == 200, r.text
    return r.json()["bookmarks"][0]


# --------------------------------------------------------------------------- #
# Saúde
# --------------------------------------------------------------------------- #
class TestSaude:
    """Endpoints de saúde."""

    def test_backend_ok(self, client: TestClient) -> None:
        """``GET /backend_ok`` devolve ``{"status": "ok"}``."""
        r = client.get("/backend_ok")
        assert r.status_code == 200
        assert r.json() == {"status": "ok"}

    def test_frontend_ok_ui_desativada(self, client: TestClient) -> None:
        """Com UI desativada, ``ui_enabled`` é ``False``."""
        r = client.get("/frontend_ok")
        assert r.status_code == 200
        assert r.json() == {"status": "ok", "ui_enabled": False}

    def test_frontend_ok_ui_ativada(self, tmp_path: Path) -> None:
        """Com UI ativada, ``ui_enabled`` é ``True`` (app mínimo p/ evitar NiceGUI)."""
        app = FastAPI()
        app.state.configuracoes = _config(tmp_path, interface_usuario_ativada=True)
        app.include_router(router_saude)
        c = TestClient(app)
        r = c.get("/frontend_ok")
        assert r.json() == {"status": "ok", "ui_enabled": True}


# --------------------------------------------------------------------------- #
# Arquivos
# --------------------------------------------------------------------------- #
class TestArquivosListagem:
    """``GET /api/v1/arquivos/listagem``."""

    URL = "/api/v1/arquivos/listagem"

    def test_raiz_vazia(self, client: TestClient) -> None:
        """Diretório raiz vazio devolve listagem vazia."""
        r = client.get(self.URL)
        assert r.status_code == 200
        body = r.json()
        assert body["itens_filhos"] == []
        assert body["total"] == 0
        assert body["caminho_pasta"] == "."

    def test_lista_arquivos_criados(self, client: TestClient, tmp_path: Path) -> None:
        """Arquivos e pastas criados aparecem na listagem."""
        raiz = tmp_path / "data"
        raiz.mkdir(exist_ok=True)
        (raiz / "a.txt").write_bytes(b"hi")
        (raiz / "sub").mkdir(exist_ok=True)

        r = client.get(self.URL)
        assert r.status_code == 200
        nomes = {e["nome"] for e in r.json()["itens_filhos"]}
        assert {"a.txt", "sub"} <= nomes

    def test_filtra_db(self, client: TestClient, tmp_path: Path) -> None:
        """Sufixos de banco (``.db`` etc.) não aparecem."""
        raiz = tmp_path / "data"
        raiz.mkdir(exist_ok=True)
        (raiz / "fav.db").write_bytes(b"x")
        (raiz / "ok.txt").write_bytes(b"x")
        r = client.get(self.URL)
        nomes = {e["nome"] for e in r.json()["itens_filhos"]}
        assert "fav.db" not in nomes
        assert "ok.txt" in nomes

    def test_caminho_inexistente(self, client: TestClient) -> None:
        """Diretório inexistente → 404 ``not_found``."""
        r = client.get(self.URL, params={"path": "naoexiste"})
        assert r.status_code == 404
        assert r.json()["error"] == "not_found"

    def test_tentativa_de_sair_da_raiz(self, client: TestClient) -> None:
        """``..`` → 400 ``path_traversal``."""
        r = client.get(self.URL, params={"path": "../fora"})
        assert r.status_code == 400
        assert r.json()["error"] == "path_traversal"

    def test_caminho_absoluto(self, client: TestClient) -> None:
        """Caminho absoluto → 400 ``invalid_path``."""
        r = client.get(self.URL, params={"path": "/etc"})
        assert r.status_code == 400
        assert r.json()["error"] == "invalid_path"

    def test_caminho_eh_arquivo(self, client: TestClient, tmp_path: Path) -> None:
        """Listar um arquivo → 400 ``not_a_directory``."""
        (tmp_path / "data").mkdir(exist_ok=True)
        (tmp_path / "data" / "a.txt").write_bytes(b"x")
        r = client.get(self.URL, params={"path": "a.txt"})
        assert r.status_code == 400
        assert r.json()["error"] == "not_a_directory"

    def test_symlink_para_fora(self, client: TestClient, tmp_path: Path) -> None:
        """Symlink-dir apontando para fora → 403 ``symlink_escape``."""
        (tmp_path / "data").mkdir(exist_ok=True)
        alvo = tmp_path / "fora"
        alvo.mkdir()
        (tmp_path / "data" / "link").symlink_to(alvo)
        r = client.get(self.URL, params={"path": "link"})
        assert r.status_code == 403
        assert r.json()["error"] == "symlink_escape"


# --------------------------------------------------------------------------- #
# Importação
# --------------------------------------------------------------------------- #
class TestImportacao:
    """``POST /api/bookmarks/importacao``."""

    URL = "/api/bookmarks/importacao"

    def test_importa_um(self, client: TestClient) -> None:
        """HTML com 1 link → ``novos=1, mesclados=0`` e schema completo."""
        r = _importar(client, _link("https://ex.com/a", "A"))
        assert r.status_code == 200
        body = r.json()
        assert body["novos"] == 1
        assert body["mesclados"] == 0
        assert body["total"] == 1
        fav = body["bookmarks"][0]
        assert fav["id"] > 0
        assert fav["titulo"] == "A"
        assert fav["url"] == "https://ex.com/a"
        assert fav["tem_icone"] is False

    def test_importa_varios(self, client: TestClient) -> None:
        """Vários links → ``novos`` igual ao número de links."""
        r = _importar(
            client,
            _link("https://ex.com/a", "A"),
            _link("https://ex.com/b", "B"),
        )
        assert r.json()["novos"] == 2

    def test_extensao_invalida(self, client: TestClient) -> None:
        """Extensão não HTML → 400 com ``detail``."""
        r = client.post(
            self.URL,
            files={"file": ("f.txt", b"x", "text/plain")},
        )
        assert r.status_code == 400
        assert "detail" in r.json()

    def test_arquivo_vazio(self, client: TestClient) -> None:
        """Conteúdo vazio → 400."""
        r = client.post(
            self.URL,
            files={"file": ("f.html", b"", "text/html")},
        )
        assert r.status_code == 400

    def test_html_vazio_sem_links(self, client: TestClient) -> None:
        """HTML válido sem links → 200 com ``novos=0``."""
        r = _importar(client)
        assert r.status_code == 200
        body = r.json()
        assert body["novos"] == 0
        assert body["mesclados"] == 0
        assert body["total"] == 0

    def test_nao_utf8(self, client: TestClient) -> None:
        """Bytes não UTF-8 → 400."""
        r = client.post(
            self.URL,
            files={"file": ("f.html", b"\xff\xfe", "text/html")},
        )
        assert r.status_code == 400

    def test_acima_do_limite(self, tmp_path: Path) -> None:
        """Upload maior que ``MAX_UPLOAD_BYTES`` → 413."""
        cfg = _config(tmp_path, tamanho_maximo_upload=100)
        app = iniciar_aplicacao(configuracoes=cfg)
        with TestClient(app) as c:
            r = c.post(
                self.URL,
                files={"file": ("f.html", b"a" * 200, "text/html")},
            )
        assert r.status_code == 413

    def test_dedup_mesmo_arquivo(self, client: TestClient) -> None:
        """Duas URLs iguais no HTML → ``novos=1, mesclados=1``."""
        r = _importar(
            client,
            _link("https://ex.com/a", "A1"),
            _link("https://ex.com/a", "A2", TAGS="tag1"),
        )
        body = r.json()
        assert body["novos"] == 1
        assert body["mesclados"] == 1

    def test_dedup_contra_existente(self, client: TestClient) -> None:
        """Segundo import com mesma URL → ``novos=0, mesclados=1``."""
        _importar_um(client, "https://ex.com/a", "Old")
        r = _importar(client, _link("https://ex.com/a", "New", TAGS="t"))
        body = r.json()
        assert body["novos"] == 0
        assert body["mesclados"] == 1

    def test_url_malformada_sem_dedup(self, client: TestClient) -> None:
        """URLs malformadas coexistem sem mesclagem."""
        r = _importar(
            client,
            _link("javascript:void(0)", "A1"),
            _link("javascript:void(0)", "A2"),
        )
        body = r.json()
        assert body["novos"] == 2
        assert body["mesclados"] == 0

    def test_preserva_icone(self, client: TestClient) -> None:
        """ICON base64 aparece como ``tem_icone=True``."""
        r = _importar(
            client,
            _link(
                "https://ex.com/a",
                "A",
                ICON=f"data:image/png;base64,{_ICONE_PNG_B64}",
            ),
        )
        assert r.json()["bookmarks"][0]["tem_icone"] is True


# --------------------------------------------------------------------------- #
# Listagem
# --------------------------------------------------------------------------- #
class TestListagemFavoritos:
    """``GET /api/bookmarks``."""

    URL = "/api/bookmarks"

    def test_vazio(self, client: TestClient) -> None:
        """Sem favoritos → ``{"itens": [], "total": 0}``."""
        r = client.get(self.URL)
        assert r.status_code == 200
        assert r.json() == {"itens": [], "total": 0}

    def test_lista(self, client: TestClient) -> None:
        """Lista favoritos importados."""
        _importar_um(client, "https://ex.com/a", "A")
        _importar_um(client, "https://ex.com/b", "B")
        r = client.get(self.URL)
        assert r.json()["total"] == 2
        assert len(r.json()["itens"]) == 2

    def test_filtro_q(self, client: TestClient) -> None:
        """Filtro ``q`` casa no título."""
        _importar_um(client, "https://ex.com/a", "banana")
        _importar_um(client, "https://ex.com/b", "maçã")
        r = client.get(self.URL, params={"q": "ban"})
        assert [f["titulo"] for f in r.json()["itens"]] == ["banana"]

    def test_filtro_tag(self, client: TestClient) -> None:
        """Filtro ``tag`` casa em etiquetas."""
        _importar(client, _link("https://ex.com/a", "A", TAGS="t1"))
        _importar(client, _link("https://ex.com/b", "B", TAGS="t2"))
        r = client.get(self.URL, params={"tag": "t1"})
        assert r.json()["total"] == 1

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
        r = client.get(self.URL, params={"pasta": "P"})
        assert r.json()["total"] == 1

    def test_ordenacao(self, client: TestClient) -> None:
        """``ordenacao=titulo_asc`` ordena por título."""
        _importar_um(client, "https://ex.com/1", "Zebra")
        _importar_um(client, "https://ex.com/2", "abelha")
        r = client.get(self.URL, params={"ordenacao": "titulo_asc"})
        assert [f["titulo"] for f in r.json()["itens"]] == [
            "abelha",
            "Zebra",
        ]

    def test_paginacao(self, client: TestClient) -> None:
        """``limite`` corta ``itens`` mas não altera ``total``."""
        for i in range(5):
            _importar_um(client, f"https://ex.com/{i}", f"t{i}")
        r = client.get(self.URL, params={"limite": 2})
        body = r.json()
        assert len(body["itens"]) == 2
        assert body["total"] == 5

    def test_ordenacao_invalida(self, client: TestClient) -> None:
        """Ordenação desconhecida → 400."""
        r = client.get(self.URL, params={"ordenacao": "xyz"})
        assert r.status_code == 400

    def test_limite_negativo(self, client: TestClient) -> None:
        """``limite < 0`` → 422 (validação do Query)."""
        r = client.get(self.URL, params={"limite": -1})
        assert r.status_code == 422


# --------------------------------------------------------------------------- #
# Obter
# --------------------------------------------------------------------------- #
class TestObterFavorito:
    """``GET /api/bookmarks/{id}``."""

    def test_encontrado(self, client: TestClient) -> None:
        """Id existente devolve o schema do favorito."""
        fav = _importar_um(client, "https://ex.com/a", "A")
        r = client.get(f"/api/bookmarks/{fav['id']}")
        assert r.status_code == 200
        assert r.json()["titulo"] == "A"

    def test_inexistente(self, client: TestClient) -> None:
        """Id inexistente → 404."""
        r = client.get("/api/bookmarks/999")
        assert r.status_code == 404


# --------------------------------------------------------------------------- #
# Atualizar
# --------------------------------------------------------------------------- #
class TestAtualizarFavorito:
    """``PATCH /api/bookmarks/{id}``."""

    def test_atualiza_titulo(self, client: TestClient) -> None:
        """PATCH com ``titulo`` altera só o título."""
        fav = _importar_um(client, "https://ex.com/a", "Antigo")
        r = client.patch(
            f"/api/bookmarks/{fav['id']}",
            json={"titulo": "Novo"},
        )
        assert r.status_code == 200
        assert r.json()["titulo"] == "Novo"
        assert r.json()["url"] == "https://ex.com/a"

    def test_inexistente(self, client: TestClient) -> None:
        """PATCH em id inexistente → 404 ``favorito_not_found``."""
        r = client.patch("/api/bookmarks/999", json={"titulo": "X"})
        assert r.status_code == 404
        assert r.json()["error"] == "favorito_not_found"

    def test_colisao_url(self, client: TestClient) -> None:
        """PATCH com URL de outro favorito → 409 com ``conflito_com``."""
        a = _importar_um(client, "https://ex.com/a", "A")
        b = _importar_um(client, "https://ex.com/b", "B")
        r = client.patch(
            f"/api/bookmarks/{b['id']}",
            json={"url": "https://ex.com/a"},
        )
        assert r.status_code == 409
        body = r.json()
        assert body["error"] == "url_already_exists"
        assert body["conflito_com"] == a["id"]

    def test_mesma_url_ok(self, client: TestClient) -> None:
        """PATCH mantendo a própria URL não colide."""
        a = _importar_um(client, "https://ex.com/a", "A")
        r = client.patch(
            f"/api/bookmarks/{a['id']}",
            json={"url": "https://ex.com/a", "titulo": "A2"},
        )
        assert r.status_code == 200
        assert r.json()["titulo"] == "A2"

    def test_limpa_etiquetas(self, client: TestClient) -> None:
        """``etiquetas=[]`` esvazia as etiquetas."""
        r = _importar(client, _link("https://ex.com/a", "A", TAGS="t1,t2"))
        fav = r.json()["bookmarks"][0]
        assert fav["etiquetas"] == ["t1", "t2"]
        r2 = client.patch(
            f"/api/bookmarks/{fav['id']}",
            json={"etiquetas": []},
        )
        assert r2.json()["etiquetas"] == []

    def test_payload_vazio(self, client: TestClient) -> None:
        """PATCH com payload vazio não altera nada."""
        fav = _importar_um(client, "https://ex.com/a", "A")
        r = client.patch(f"/api/bookmarks/{fav['id']}", json={})
        assert r.status_code == 200
        assert r.json()["titulo"] == "A"


# --------------------------------------------------------------------------- #
# Remover
# --------------------------------------------------------------------------- #
class TestRemoverFavorito:
    """``DELETE /api/bookmarks/{id}``."""

    def test_ok(self, client: TestClient) -> None:
        """DELETE em id existente → 204; GET depois → 404."""
        fav = _importar_um(client)
        r = client.delete(f"/api/bookmarks/{fav['id']}")
        assert r.status_code == 204
        r2 = client.get(f"/api/bookmarks/{fav['id']}")
        assert r2.status_code == 404

    def test_inexistente(self, client: TestClient) -> None:
        """DELETE em id inexistente → 404."""
        r = client.delete("/api/bookmarks/999")
        assert r.status_code == 404


# --------------------------------------------------------------------------- #
# Ícone
# --------------------------------------------------------------------------- #
class TestIcone:
    """``GET /api/bookmarks/{id}/icone``."""

    def test_retorna_bytes_png(self, client: TestClient) -> None:
        """Favorito com ícone PNG devolve bytes com ``image/png``."""
        r = _importar(
            client,
            _link(
                "https://ex.com/a",
                "A",
                ICON=f"data:image/png;base64,{_ICONE_PNG_B64}",
            ),
        )
        fav = r.json()["bookmarks"][0]
        r2 = client.get(f"/api/bookmarks/{fav['id']}/icone")
        assert r2.status_code == 200
        assert r2.headers["content-type"].startswith("image/png")
        assert r2.content == b"PNG"

    def test_retorna_bytes_svg(self, client: TestClient) -> None:
        """Ícone SVG sem base64 decodifica corretamente."""
        r = _importar(
            client,
            _link("https://ex.com/a", "A", ICON=_ICONE_SVG_URI),
        )
        fav = r.json()["bookmarks"][0]
        r2 = client.get(f"/api/bookmarks/{fav['id']}/icone")
        assert r2.status_code == 200
        assert r2.headers["content-type"].startswith("image/svg+xml")
        assert r2.content == b"<svg/>"

    def test_sem_icone(self, client: TestClient) -> None:
        """Favorito sem ícone → 404."""
        fav = _importar_um(client)
        r = client.get(f"/api/bookmarks/{fav['id']}/icone")
        assert r.status_code == 404

    def test_id_inexistente(self, client: TestClient) -> None:
        """Id inexistente → 404."""
        r = client.get("/api/bookmarks/999/icone")
        assert r.status_code == 404


# --------------------------------------------------------------------------- #
# Exportação
# --------------------------------------------------------------------------- #
class TestExportacao:
    """``GET /api/bookmarks/exportacao``."""

    URL = "/api/bookmarks/exportacao"

    def test_json_default(self, client: TestClient) -> None:
        """Sem ``format`` → JSON."""
        _importar_um(client, "https://ex.com/a", "A")
        r = client.get(self.URL)
        assert r.status_code == 200
        assert r.headers["content-type"].startswith("application/json")
        data = r.json()
        assert len(data) == 1
        assert data[0]["title"] == "A"

    def test_csv(self, client: TestClient) -> None:
        """``format=csv`` → CSV."""
        _importar_um(client, "https://ex.com/a", "A")
        r = client.get(self.URL, params={"format": "csv"})
        assert r.status_code == 200
        assert r.headers["content-type"].startswith("text/csv")
        assert "title,url,data_adicao,folder_path" in r.text

    def test_markdown(self, client: TestClient) -> None:
        """``format=markdown`` → Markdown."""
        _importar_um(client, "https://ex.com/a", "A")
        r = client.get(self.URL, params={"format": "markdown"})
        assert r.status_code == 200
        assert r.headers["content-type"].startswith("text/markdown")
        assert "# Favoritos Exportados" in r.text

    def test_md_alias(self, client: TestClient) -> None:
        """``format=md`` é tratado como Markdown."""
        _importar_um(client)
        r = client.get(self.URL, params={"format": "md"})
        assert r.headers["content-type"].startswith("text/markdown")

    def test_formato_invalido(self, client: TestClient) -> None:
        """Formato não suportado → 400."""
        r = client.get(self.URL, params={"format": "xml"})
        assert r.status_code == 400

    def test_filtros_aplicados(self, client: TestClient) -> None:
        """Filtros de query são aplicados antes de exportar."""
        _importar_um(client, "https://ex.com/a", "banana")
        _importar_um(client, "https://ex.com/b", "maçã")
        r = client.get(self.URL, params={"format": "json", "q": "ban"})
        assert len(r.json()) == 1
