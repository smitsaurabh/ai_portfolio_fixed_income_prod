"""
Production settings — loaded from environment variables / .env file.
All secrets come from env; no hardcoded values.
"""
from __future__ import annotations

import secrets
from enum import Enum
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import AnyHttpUrl, Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Environment(str, Enum):
    DEVELOPMENT = "development"
    STAGING     = "staging"
    PRODUCTION  = "production"


class LLMProviderSetting(str, Enum):
    OLLAMA    = "ollama"
    ANTHROPIC = "anthropic"
    OPENAI    = "openai"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Application ──────────────────────────────────────────────────────────
    APP_NAME:        str         = "India Fixed Income Portfolio Builder"
    APP_VERSION:     str         = "2.0.0"
    ENVIRONMENT:     Environment = Environment.PRODUCTION
    DEBUG:           bool        = False
    SECRET_KEY:      str         = Field(default_factory=lambda: secrets.token_hex(32))

    # ── Server ───────────────────────────────────────────────────────────────
    HOST:            str  = "0.0.0.0"
    PORT:            int  = 8000
    WORKERS:         int  = 4
    RELOAD:          bool = False              # never True in production
    LOG_LEVEL:       str  = "info"

    # ── CORS ─────────────────────────────────────────────────────────────────
    ALLOWED_ORIGINS: list[str] = Field(default=["http://localhost:3000"])
    ALLOWED_HOSTS:   list[str] = Field(default=["*"])

    # ── API security ─────────────────────────────────────────────────────────
    API_KEY_HEADER:  str  = "X-API-Key"
    API_KEYS:        list[str] = Field(default=[])   # comma-sep in env: API_KEYS=key1,key2
    REQUIRE_API_KEY: bool = False                    # set True in production

    # ── Rate limiting ────────────────────────────────────────────────────────
    RATE_LIMIT_BUILD:        str = "30/minute"       # /portfolio/build
    RATE_LIMIT_BUILD_AI:     str = "10/minute"       # /portfolio/build-with-ai (LLM cost)
    RATE_LIMIT_LLM_SWITCH:   str = "20/minute"

    # ── LLM providers ────────────────────────────────────────────────────────
    LLM_PROVIDER:            LLMProviderSetting = LLMProviderSetting.OLLAMA
    LLM_FALLBACK_ENABLED:    bool               = True
    LLM_TIMEOUT_SECONDS:     int                = 120
    LLM_MAX_TOKENS:          int                = 700
    LLM_TEMPERATURE:         float              = 0.3

    # Ollama
    OLLAMA_BASE_URL:         str  = "http://localhost:11434"
    OLLAMA_MODEL:            str  = "deepseek-r1:14b"

    # Anthropic
    ANTHROPIC_API_KEY:       str  = ""
    ANTHROPIC_MODEL:         str  = "claude-opus-4-6"

    # OpenAI-compatible
    OPENAI_API_KEY:          str  = ""
    OPENAI_BASE_URL:         str  = "https://api.openai.com/v1"
    OPENAI_MODEL:            str  = "gpt-4o"

    # ── Database (optional — for audit log / portfolio history) ───────────────
    DATABASE_URL:            str  = ""   # postgresql+asyncpg://user:pass@host/db
    DB_POOL_SIZE:            int  = 5
    DB_MAX_OVERFLOW:         int  = 10
    DB_POOL_TIMEOUT:         int  = 30

    # ── Redis (optional — for rate limiting + caching) ────────────────────────
    REDIS_URL:               str  = ""   # redis://localhost:6379/0
    CACHE_TTL_SECONDS:       int  = 300  # 5 min for portfolio build cache

    # ── Monitoring ────────────────────────────────────────────────────────────
    SENTRY_DSN:              str  = ""
    METRICS_ENABLED:         bool = True
    METRICS_PATH:            str  = "/metrics"

    # ── Security headers ──────────────────────────────────────────────────────
    ENABLE_SECURITY_HEADERS: bool = True
    CONTENT_SECURITY_POLICY: str  = (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline' cdnjs.cloudflare.com; "
        "style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data:; "
        "connect-src 'self'"
    )

    # ── Paths ─────────────────────────────────────────────────────────────────
    BASE_DIR: Path = Path(__file__).parent.parent
    UI_DIR:   Path = Field(default_factory=lambda: Path(__file__).parent.parent / "ui")

    @field_validator("LOG_LEVEL")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        valid = {"debug", "info", "warning", "error", "critical"}
        if v.lower() not in valid:
            raise ValueError(f"LOG_LEVEL must be one of {valid}")
        return v.lower()

    @field_validator("WORKERS")
    @classmethod
    def validate_workers(cls, v: int) -> int:
        if v < 1 or v > 32:
            raise ValueError("WORKERS must be between 1 and 32")
        return v

    @field_validator("LLM_TEMPERATURE")
    @classmethod
    def validate_temperature(cls, v: float) -> float:
        if not 0.0 <= v <= 1.0:
            raise ValueError("LLM_TEMPERATURE must be between 0.0 and 1.0")
        return v

    @model_validator(mode="after")
    def set_derived_paths(self) -> "Settings":
        if self.UI_DIR is None:
            self.UI_DIR = self.BASE_DIR / "ui"
        if self.ENVIRONMENT == Environment.PRODUCTION and self.DEBUG:
            raise ValueError("DEBUG must be False in production")
        if self.ENVIRONMENT == Environment.PRODUCTION and not self.SECRET_KEY:
            raise ValueError("SECRET_KEY must be set in production")
        return self

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == Environment.PRODUCTION

    @property
    def is_development(self) -> bool:
        return self.ENVIRONMENT == Environment.DEVELOPMENT

    @property
    def db_configured(self) -> bool:
        return bool(self.DATABASE_URL)

    @property
    def redis_configured(self) -> bool:
        return bool(self.REDIS_URL)

    @property
    def sentry_configured(self) -> bool:
        return bool(self.SENTRY_DSN)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings singleton."""
    return Settings()
