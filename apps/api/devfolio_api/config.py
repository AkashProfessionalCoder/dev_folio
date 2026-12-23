"""Settings, read from environment variables (and .env in development).

Nothing in here is ever logged or returned by an endpoint.
"""
from functools import lru_cache
from typing import Annotated

from pydantic import field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: str = "development"
    database_url: str = "postgresql+psycopg://postgres@localhost:5432/devfolio"
    jwt_secret: str = ""
    jwt_ttl_minutes: int = 60 * 24 * 7
    cors_origins: Annotated[list[str], NoDecode] = ["http://localhost:5173"]
    encryption_key: str = ""
    github_api_url: str = "https://api.github.com"
    session_cookie: str = "df_session"
    # Upper bound on what a single component version may carry, to keep releases small.
    max_component_bytes: int = 200_000
    # Uploaded images: size of one file, and everything one user may store.
    # Open reports from this many different people hide a component until a maintainer reviews it. 0 = never.
    auto_flag_reports: int = 3
    max_asset_bytes: int = 2_000_000
    max_asset_bytes_per_user: int = 25_000_000
    # Public URL of this API, used for image URLs in previews. Empty = the request's own host.
    public_api_url: str = ""

    @field_validator("cors_origins", mode="before")
    @classmethod
    def split_origins(cls, v):
        if isinstance(v, str):
            return [o.strip() for o in v.split(",") if o.strip()]
        return v

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    if not settings.jwt_secret:
        if settings.is_production:
            raise RuntimeError("JWT_SECRET must be set in production")
        # Development only: a per-process secret, so sessions reset on restart.
        import secrets

        settings.jwt_secret = secrets.token_urlsafe(48)
    if "*" in settings.cors_origins:
        raise RuntimeError("CORS_ORIGINS may not contain '*' because the API uses cookies")
    return settings
