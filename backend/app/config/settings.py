"""Application settings loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Resolve .env from the backend root rather than from the caller's current directory.
# This keeps `python -m scripts...` and direct script execution consistent on Windows.
BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Central configuration for the Aquasilure API."""

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_ROOT / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "AquaSilure API"
    app_env: str = "development"
    app_debug: bool = True
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    api_v1_prefix: str = "/api/v1"

    mysql_host: str = "127.0.0.1"
    mysql_port: int = 3306
    mysql_user: str = "aquasilure"
    mysql_password: str = "change_me"
    mysql_database: str = "aquasilure_db"

    secret_key: str = Field(
        default="dev-only-change-me-to-a-long-random-secret-key-32+",
        min_length=16,
    )
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7

    cors_origins: str = "http://localhost:3000,http://localhost:5173"
    station_api_key_header: str = "X-Station-Api-Key"

    # --- MVP hardening ---
    rate_limit_enabled: bool = True
    rate_limit_auth_per_minute: int = 20
    rate_limit_iot_per_minute: int = 120
    rate_limit_default_per_minute: int = 300

    iot_max_mesures_per_lot: int = 50
    iot_max_timestamp_skew_hours: int = 48
    iot_reject_future_skew_minutes: int = 15

    security_headers_enabled: bool = True
    docs_enabled: bool = True  # set false in locked-down prod if desired

    @property
    def is_production(self) -> bool:
        return self.app_env in {"production", "prod"}

    @property
    def database_url(self) -> str:
        """Async SQLAlchemy URL (aiomysql)."""
        return (
            f"mysql+aiomysql://{self.mysql_user}:{self.mysql_password}"
            f"@{self.mysql_host}:{self.mysql_port}/{self.mysql_database}"
            f"?charset=utf8mb4"
        )

    @property
    def database_url_sync(self) -> str:
        """Sync URL (pymysql) for scripts / Alembic if needed."""
        return (
            f"mysql+pymysql://{self.mysql_user}:{self.mysql_password}"
            f"@{self.mysql_host}:{self.mysql_port}/{self.mysql_database}"
            f"?charset=utf8mb4"
        )

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @field_validator("app_env")
    @classmethod
    def normalize_env(cls, v: str) -> str:
        return v.lower().strip()


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
