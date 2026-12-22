"""Configuração central da aplicação."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic.fields import FieldInfo
from pydantic_settings import (
    BaseSettings,
    DotEnvSettingsSource,
    EnvSettingsSource,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
)


class _FonteAmbienteCORS(EnvSettingsSource):
    """Lê CORS_ORIGINS como string separada por vírgulas."""

    def decode_complex_value(
        self,
        field_name: str,
        field: FieldInfo,
        value: object,
    ) -> object:
        if field_name == "origens_cors" and isinstance(value, str):
            return [origem.strip() for origem in value.split(",") if origem.strip()]
        return super().decode_complex_value(field_name, field, value)


class _FonteArquivoCORS(DotEnvSettingsSource):
    """Lê CORS_ORIGINS do arquivo .env."""

    def decode_complex_value(
        self,
        field_name: str,
        field: FieldInfo,
        value: object,
    ) -> object:
        if field_name == "origens_cors" and isinstance(value, str):
            return [origem.strip() for origem in value.split(",") if origem.strip()]
        return super().decode_complex_value(field_name, field, value)


class ConfiguracoesAplicacao(BaseSettings):
    """Configurações validadas da aplicação."""

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=False,
        env_file_encoding="utf-8",
        extra="ignore",
        validate_by_name=True,
        validate_by_alias=True,
    )

    raiz_sistema_arquivos: Path = Field(
        default=Path.cwd() / "data",
        alias="FILESYSTEM_ROOT",
    )
    caminho_banco_favoritos: Path = Field(
        default=Path.cwd() / "data" / "favoritos.db",
        alias="BOOKMARKS_DB_PATH",
    )
    interface_usuario_ativada: bool = Field(default=False, alias="UI_ENABLED")
    prefixo_api: str = Field(default="/api/v1", alias="API_PREFIX")
    nivel_logs: str = Field(default="INFO", alias="LOG_LEVEL")
    tamanho_maximo_upload: int = Field(
        default=10 * 1024 * 1024,
        alias="MAX_UPLOAD_BYTES",
    )
    origens_cors: list[str] = Field(
        default=["http://localhost:8080"],
        alias="CORS_ORIGINS",
    )

    @field_validator("origens_cors", mode="before")
    @classmethod
    def analisar_origens_cors(cls, valor: object) -> object:
        """Converte uma string separada por vírgulas em lista."""
        if isinstance(valor, str):
            return [origem.strip() for origem in valor.split(",") if origem.strip()]
        return valor

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        """Substitui fontes complexas para aceitar CORS por string."""
        del env_settings
        del dotenv_settings
        return (
            init_settings,
            _FonteAmbienteCORS(settings_cls),
            _FonteArquivoCORS(settings_cls),
            file_secret_settings,
        )


@lru_cache
def obter_configuracoes() -> ConfiguracoesAplicacao:
    """Retorna uma instância única das configurações."""
    return ConfiguracoesAplicacao()
