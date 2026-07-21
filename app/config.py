"""
app/config.py — Application settings via Pydantic BaseSettings.

All configuration is loaded from environment variables / .env file.
Secret values are validated at startup to enforce security requirements.
"""

from __future__ import annotations

from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
    )

    # ── Application ────────────────────────────────────────────────────────────
    APP_NAME: str = "COP API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"

    # ── Security ───────────────────────────────────────────────────────────────
    SECRET_KEY: str                               # min 32 chars enforced below
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # ── Database ───────────────────────────────────────────────────────────────
    DATABASE_URL: str                             # mysql+asyncmy://user:pass@host:3306/db
    DB_SSL_REQUIRED: bool = True                  # enforce TLS to MySQL

    # ── CORS ───────────────────────────────────────────────────────────────────
    CORS_ORIGINS: List[str] = []                  # empty = deny all cross-origin

    # ── Rate Limiting ──────────────────────────────────────────────────────────
    RATE_LIMIT_PER_MINUTE: int = 60

    # ── Server ─────────────────────────────────────────────────────────────────
    HOST: str = "0.0.0.0"
    PORT: int = 8443                              # HTTPS port
    SSL_KEYFILE: str | None = None
    SSL_CERTFILE: str | None = None

    # ── Validators ─────────────────────────────────────────────────────────────

    @field_validator("SECRET_KEY")
    @classmethod
    def secret_key_strength(cls, v: str) -> str:
        if len(v) < 32:
            raise ValueError(
                "SECRET_KEY must be at least 32 characters — "
                "generate one with: python -c \"import secrets; print(secrets.token_hex(32))\""
            )
        return v

    @field_validator("DATABASE_URL")
    @classmethod
    def database_url_must_use_async_driver(cls, v: str) -> str:
        valid_prefixes = ("mysql+asyncmy://", "mysql+aiomysql://")
        if not v.startswith(valid_prefixes):
            raise ValueError(
                f"DATABASE_URL must use one of {valid_prefixes}. "
                "Example: mysql+asyncmy://user:pass@localhost:3306/mydb"
            )
        return v


# Singleton — imported across the application
settings = Settings()
