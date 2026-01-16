from functools import lru_cache
from typing import Any, Dict

from pydantic_settings import BaseSettings

from app.core.vault import read_vault_secrets


class Settings(BaseSettings):
    app_env: str = "local"
    log_level: str = "INFO"
    database_url: str = "postgresql+psycopg2://licitar:licitar@localhost:5432/licitar"
    redis_url: str = "redis://localhost:6379/0"
    licitar_base_url: str = "https://app.licitardigital.com.br/api/v1/partner"
    client_id: str | None = None
    client_secret: str | None = None
    internal_webhook_token: str | None = None
    telegram_token: str | None = None
    telegram_chat_id: str | None = None

    vault_addr: str | None = None
    vault_token: str | None = None
    vault_secret_path: str | None = None

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    secrets: Dict[str, Any] = {}
    if settings.vault_addr and settings.vault_token and settings.vault_secret_path:
        secrets = read_vault_secrets(
            settings.vault_addr,
            settings.vault_token,
            settings.vault_secret_path,
        )

    key_map = {\n+        \"clientId\": \"client_id\",\n+        \"clientSecret\": \"client_secret\",\n+        \"base_url\": \"licitar_base_url\",\n+    }\n+\n+    for key, value in secrets.items():\n+        mapped_key = key_map.get(key, key)\n+        if hasattr(settings, mapped_key) and value is not None:\n+            setattr(settings, mapped_key, value)

    return settings
