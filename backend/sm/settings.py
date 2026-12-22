from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = Field(default="secrets-manager", alias="SM_APP_NAME")
    debug: bool = Field(default=False, alias="SM_DEBUG")
    cors_origins: str = Field(default="*", alias="SM_CORS_ORIGINS")

    database_url: str = Field(
        default="postgresql+psycopg://secrets:secrets@127.0.0.1:5432/secrets_manager",
        alias="DATABASE_URL",
    )
    redis_url: str = Field(default="redis://127.0.0.1:6379/1", alias="REDIS_URL")

    tenancy_db_mode: str = Field(default="shared", alias="SM_TENANCY_DB_MODE")

    bootstrap_admin_token: str | None = Field(default=None, alias="SM_BOOTSTRAP_ADMIN_TOKEN")
    bootstrap_firm_name: str = Field(default="Default Firm", alias="SM_BOOTSTRAP_FIRM_NAME")
    bootstrap_firm_slug: str = Field(default="default", alias="SM_BOOTSTRAP_FIRM_SLUG")

    # Base64-encoded 32-byte KEK for LocalKmsProvider
    local_kek_base64: str | None = Field(default=None, alias="SM_LOCAL_KEK_BASE64")


@lru_cache
def get_settings() -> Settings:
    return Settings()
