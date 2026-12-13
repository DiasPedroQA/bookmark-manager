"""Backend/src/infrastructure/config.py.

Configuração central da aplicação.
"""

from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic.fields import FieldInfo
from pydantic_settings import (
    BaseSettings,
    DotEnvSettingsSource,
    EnvSettingsSource,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
)


class _CommaSeparatedEnvSource(EnvSettingsSource):
    """Lê CORS_ORIGINS como lista separada por vírgulas."""

    def decode_complex_value(
        self,
        field_name: str,
        field: FieldInfo,
        value: object,
    ) -> object:
        if field_name == "cors_origins" and isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return super().decode_complex_value(field_name, field, value)


class _CommaSeparatedDotEnvSource(DotEnvSettingsSource):
    """Lê CORS_ORIGINS do .env como lista separada por vírgulas."""

    def decode_complex_value(
        self,
        field_name: str,
        field: FieldInfo,
        value: object,
    ) -> object:
        if field_name == "cors_origins" and isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return super().decode_complex_value(field_name, field, value)


class Settings(BaseSettings):
    """Configurações validadas da aplicação."""

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=False,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    filesystem_root: Path = Path.cwd() / "data"
    ui_enabled: bool = False
    api_prefix: str = "/api/v1"
    log_level: str = "INFO"
    max_upload_bytes: int = 10 * 1024 * 1024
    cors_origins: list[str] = ["http://localhost:8080"]

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: object) -> object:
        """Aceita lista ou string separada por vírgulas."""
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @classmethod
    def settings_customise_sources(  # pylint: disable=too-many-arguments,too-many-positional-arguments
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        """Configura fontes de ambiente e arquivo."""
        del env_settings
        del dotenv_settings
        return (
            init_settings,
            _CommaSeparatedEnvSource(settings_cls),
            _CommaSeparatedDotEnvSource(settings_cls),
            file_secret_settings,
        )


@lru_cache
def get_settings() -> Settings:
    """Retorna uma instância única de settings."""
    return Settings()
