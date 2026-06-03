from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(Path(__file__).resolve().parents[3] / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = Field(default="development", alias="APP_ENV")
    backend_host: str = Field(default="0.0.0.0", alias="BACKEND_HOST")
    backend_port: int = Field(default=8000, alias="BACKEND_PORT")
    database_url: str = Field(default="postgresql+psycopg://postgres:postgres@localhost:5432/eval_platform", alias="DATABASE_URL")
    redis_url: str = Field(default="redis://localhost:6379/0", alias="REDIS_URL")
    s3_endpoint_url: str = Field(default="http://localhost:9000", alias="S3_ENDPOINT_URL")
    s3_access_key: str = Field(default="minioadmin", alias="S3_ACCESS_KEY")
    s3_secret_key: str = Field(default="minioadmin", alias="S3_SECRET_KEY")
    s3_bucket: str = Field(default="eval-platform", alias="S3_BUCKET")
    s3_region: str = Field(default="us-east-1", alias="S3_REGION")
    s3_use_ssl: bool = Field(default=False, alias="S3_USE_SSL")
    anthropic_api_key: str | None = Field(default=None, alias="ANTHROPIC_API_KEY")
    openai_api_key: str | None = Field(default=None, alias="OPENAI_API_KEY")
    prolific_api_key: str | None = Field(default=None, alias="PROLIFIC_API_KEY")
    prolific_webhook_secret: str | None = Field(default=None, alias="PROLIFIC_WEBHOOK_SECRET")
    jwt_signing_secret: str = Field(default="change-me", alias="JWT_SIGNING_SECRET")
    auth_secret: str = Field(default="change-me", alias="AUTH_SECRET")

    def __init__(self, **kwargs: object) -> None:
        super().__init__(**kwargs)
        if self.app_env == "production":
            if self.jwt_signing_secret == "change-me":
                raise ValueError("JWT_SIGNING_SECRET must be set in production")
            if self.auth_secret == "change-me":
                raise ValueError("AUTH_SECRET must be set in production")
    nextauth_url: str = Field(default="http://localhost:3000", alias="NEXTAUTH_URL")
    next_public_api_base_url: str = Field(default="http://localhost:8000", alias="NEXT_PUBLIC_API_BASE_URL")
    offline_mode: bool = Field(default=True, alias="OFFLINE_MODE")
    enable_prolific: bool = Field(default=False, alias="ENABLE_PROLIFIC")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
