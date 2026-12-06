"""Testes dos endpoints de bookmarks."""

from fastapi.testclient import TestClient
from httpx import Response
from pytest import MonkeyPatch

from backend.app import config
from backend.app.main import app

client = TestClient(app)


def test_import_retorna_um_bookmark() -> None:
    """Upload de HTML com um link retorna o bookmark extraído."""
    html = b"""
    <DL><p>
      <DT><A HREF="https://openai.com" ADD_DATE="1715000000">OpenAI</A>
    </DL><p>
    """
    response: Response = _post_html(conteudo=html)
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["bookmarks"][0] == {
        "titulo": "OpenAI",
        "url": "https://openai.com",
        "add_date": "1715000000",
        "caminho_da_pasta": [],
    }


def test_import_preserva_pastas_aninhadas() -> None:
    """Caminho de pasta vira lista no JSON, do mais externo ao mais interno."""
    html = b"""
    <DL><p>
      <DT><H3>Tech</H3>
      <DL><p>
        <DT><H3>Python</H3>
        <DL><p>
          <DT><A HREF="https://x.example">X</A>
        </DL><p>
      </DL><p>
    </DL><p>
    """
    response: Response = _post_html(conteudo=html)
    assert response.status_code == 200
    data = response.json()
    assert data["bookmarks"][0]["caminho_da_pasta"] == ["Tech", "Python"]


def test_import_arquivo_sem_bookmarks() -> None:
    """HTML vazio retorna total=0 e lista vazia, não erro."""
    response: Response = _post_html(conteudo=b"<html></html>")
    assert response.status_code == 200
    assert response.json() == {"total": 0, "bookmarks": []}


def test_import_rejeita_extensao_invalida() -> None:
    """`.txt` vira 400."""
    response: Response = _post_html(conteudo=b"whatever", filename="bookmarks.txt")
    assert response.status_code == 400
    assert "extensão" in response.json()["detail"]


def test_import_aceita_htm() -> None:
    """`.htm` também é aceito."""
    response: Response = _post_html(conteudo=b"<html></html>", filename="bookmarks.htm")
    assert response.status_code == 200


def test_import_rejeita_arquivo_vazio() -> None:
    """Bytes vazios viram 400."""
    response: Response = _post_html(conteudo=b"")
    assert response.status_code == 400
    assert response.json()["detail"] == "Arquivo vazio"


def test_import_rejeita_nao_utf8() -> None:
    """Bytes que não decodificam em UTF-8 viram 400."""
    response: Response = _post_html(conteudo=b"\xff\xfe\x00\x00")
    assert response.status_code == 400
    assert "UTF-8" in response.json()["detail"]


def test_import_sem_arquivo_retorna_422() -> None:
    """Sem o campo `file` no multipart, FastAPI responde 422."""
    response = client.post("/api/bookmarks/import")
    assert response.status_code == 422


def test_import_aceita_bom_utf8() -> None:
    """BOM UTF-8 no início do arquivo não quebra o parser."""
    html = b"\xef\xbb\xbf<DL><p><DT><A HREF='https://x.example'>X</A></DL><p>"
    response: Response = _post_html(conteudo=html)
    assert response.status_code == 200
    assert response.json()["total"] == 1


def test_import_rejeita_arquivo_acima_do_limite(monkeypatch: MonkeyPatch) -> None:
    """Arquivo maior que `MAX_UPLOAD_BYTES` vira 413."""
    monkeypatch.setattr(config, "MAX_UPLOAD_BYTES", 50)
    html: bytes = b"<html>" + (b"x" * 100) + b"</html>"
    response: Response = _post_html(conteudo=html)
    assert response.status_code == 413
    assert "limite" in response.json()["detail"]


def _post_html(conteudo: bytes, filename: str = "bookmarks.html") -> Response:
    """Atalho para o POST com upload multipart."""
    return client.post(
        "/api/bookmarks/import",
        files={"file": (filename, conteudo, "text/html")},
    )
