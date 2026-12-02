"""Ortam değişkenlerinden okunan uygulama ayarları.

Ayarlar yalnızca burada okunur; `core/` paketi ortam değişkenlerine erişmez (CLAUDE.md §3).
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"
    log_level: str = "INFO"
    database_url: str | None = None
    max_individuals: int = 40
    # Derlenmiş React uygulamasının yolu; Docker imajında da aynı göreli konuma kopyalanır.
    frontend_dist_dir: str = "src/frontend/dist"


@lru_cache
def get_settings() -> Settings:
    return Settings()
