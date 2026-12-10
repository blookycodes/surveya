from functools import lru_cache
from typing import Literal
from pydantic import AliasChoices, Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

EXAMPLE_JWT_SECRETS = {
    "",
    "change-me-in-production-use-32-plus-random-chars",
    "replace-with-strong-random-secret",
    "dev-only-insecure-secret-change-in-prod",
}


def normalize_database_url(url: str) -> str:
    """Normalize postgres:// and postgresql:// URLs to use the psycopg driver."""
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://") :]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://") :]
    return url


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    env: Literal["development", "production"] = "development"
    port: int = 8000
    database_url: str = "sqlite:///./land_records.db"
    jwt_secret: str = Field(
        default="dev-only-insecure-secret-change-in-prod",
        validation_alias=AliasChoices("JWT_SECRET", "JWT_SECRET_KEY"),
    )
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    upload_dir: str = "./uploads"
    disable_docs: bool = False
    allow_seed: bool = False

    extractor_mode: str = "mock"
    vision_api_url: str = ""
    vision_api_key: str = ""
    vision_model: str = "gpt-4o-mini"

    area_warn_pct: float = 5.0
    area_flag_pct: float = 15.0
    double_sale_days: int = 30
    overlap_flag_acres: float = 0.05
    alteration_warn_conf: float = 0.75
    alteration_flag_conf: float = 0.55
    auto_approve_confidence: float = 0.90
    ocr_fallback_threshold: float = 0.70

    portal_rate_limit_per_min: int = 60
    cors_origins: str = "*"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @field_validator("database_url", mode="before")
    @classmethod
    def _normalize_db_url(cls, value: str) -> str:
        return normalize_database_url(value)

    @model_validator(mode="after")
    def _validate_production(self) -> "Settings":
        if self.env == "production":
            if self.jwt_secret.strip() in EXAMPLE_JWT_SECRETS:
                raise ValueError(
                    "JWT_SECRET must be set to a strong non-default value in production"
                )
            origins = [o.strip() for o in self.cors_origins.split(",") if o.strip()]
            if not origins or "*" in origins:
                raise ValueError(
                    "CORS_ORIGINS must specify explicit origins without '*' in production"
                )
        return self

    @property
    def jwt_secret_key(self) -> str:
        return self.jwt_secret


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
