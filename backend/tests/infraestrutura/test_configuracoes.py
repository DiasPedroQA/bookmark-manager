"""Testes de ``ConfiguracoesAplicacao``."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.infraestrutura.configuracoes import (
    ConfiguracoesAplicacao,
    obter_configuracoes,
)


class TestDefaults:
    """Valores padrão sem env vars."""

    def test_defaults(self) -> None:
        """Sem env vars, todos os campos usam o default documentado."""
        c = ConfiguracoesAplicacao()
        assert c.interface_usuario_ativada is False
        assert c.prefixo_api == "/api/v1"
        assert c.nivel_logs == "INFO"
        assert c.tamanho_maximo_upload == 10 * 1024 * 1024
        assert c.origens_cors == ["http://localhost:8080"]
        assert Path(c.caminho_banco_favoritos).name == "favoritos.db"

    def test_raiz_default_e_data(self) -> None:
        """``raiz_sistema_arquivos`` default é ``./data``."""
        c = ConfiguracoesAplicacao()
        assert Path(c.raiz_sistema_arquivos).name == "data"


class TestEnvOverride:
    """Sobrescrita por variáveis de ambiente."""

    def test_ui_enabled(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """``UI_ENABLED=true`` ativa a interface."""
        monkeypatch.setenv("UI_ENABLED", "true")
        assert ConfiguracoesAplicacao().interface_usuario_ativada is True

    def test_bookmarks_db_path(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """``BOOKMARKS_DB_PATH`` sobrescreve o caminho do banco."""
        monkeypatch.setenv("BOOKMARKS_DB_PATH", "/tmp/x.db")
        c = ConfiguracoesAplicacao()
        assert str(c.caminho_banco_favoritos) == "/tmp/x.db"

    def test_max_upload_bytes(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """``MAX_UPLOAD_BYTES`` sobrescreve o limite de upload."""
        monkeypatch.setenv("MAX_UPLOAD_BYTES", "1024")
        assert ConfiguracoesAplicacao().tamanho_maximo_upload == 1024


class TestCors:
    """Parsing de ``CORS_ORIGINS``."""

    def test_string_vira_lista(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """String separada por vírgula vira lista."""
        monkeypatch.setenv("CORS_ORIGINS", "https://a.com, https://b.com")
        c = ConfiguracoesAplicacao()
        assert c.origens_cors == ["https://a.com", "https://b.com"]

    def test_lista_via_init(self) -> None:
        """Também aceita lista via kwargs do construtor."""
        c: ConfiguracoesAplicacao = ConfiguracoesAplicacao.model_validate(
            {"origens_cors": ["https://c.com"]})
        assert c.origens_cors == ["https://c.com"]


class TestCache:
    """Comportamento do ``lru_cache`` em ``obter_configuracoes``."""

    def test_retorna_mesma_instancia(self) -> None:
        """Chamadas consecutivas devolvem a mesma instância."""
        assert obter_configuracoes() is obter_configuracoes()

    def test_reflete_env_apos_cache_clear(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Após ``cache_clear``, env vars novas são lidas."""
        obter_configuracoes.cache_clear()
        monkeypatch.setenv("UI_ENABLED", "true")
        assert obter_configuracoes().interface_usuario_ativada is True
