import logging
import secrets
from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

SRC = Path(__file__).parents[2]


class Config(BaseSettings):
    model_config = SettingsConfigDict(env_file="config.env", extra="ignore", hide_input_in_errors=True)

    DEBUG: bool = True

    # Every clinic is served at <slug>.BASE_DOMAIN, the admin panel at admin.BASE_DOMAIN.
    BASE_DOMAIN: str = "localhost"

    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/postgres"

    JWT_SECRET_KEY: str = "secret"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_TIME: int = 60 * 60 * 12  # 12 hours

    MEDIA_DIR: Path = SRC / "media"
    # Encrypts recordings. Without it they cannot be opened, so it is never generated silently.
    DATA_ENCRYPTION_KEY: SecretStr = SecretStr("")

    MODELS_DIR: Path = SRC / "whisper_models"
    WHISPER_WORKERS: int = 0  # phrases recognized at the same time, 0 means one per 4 processors, at least 2
    WHISPER_THREADS: int = 0  # processors per phrase, 0 shares all processors between the workers

    # Optional service with the OpenAI transcription API, for example https://api.openai.com/v1
    CLOUD_ASR_URL: str = ""
    CLOUD_ASR_API_KEY: SecretStr = SecretStr("")
    CLOUD_ASR_MODEL: str = "gpt-4o-transcribe"
    CLOUD_ASR_PRICE_PER_MINUTE: float = 0.006  # USD, for the cost report

    OLLAMA_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.2"

    # Prometheus metrics, on a port of their own that is not public; 0 switches them off.
    METRICS_PORT: int = 0

    # Requests and costs of every clinic; without an address nothing is recorded.
    LANGFUSE_URL: str = ""
    LANGFUSE_PUBLIC_KEY: str = ""
    LANGFUSE_SECRET_KEY: SecretStr = SecretStr("")

    @property
    def admin_domain(self) -> str:
        return f"admin.{self.BASE_DOMAIN}"

    @model_validator(mode="after")
    def require_encryption_key(self) -> "Config":
        if not self.DEBUG and len(self.DATA_ENCRYPTION_KEY.get_secret_value()) < 32:
            raise ValueError("DATA_ENCRYPTION_KEY must have at least 32 characters: openssl rand -hex 32")
        return self

    @field_validator("CLOUD_ASR_URL")
    @classmethod
    def require_https(cls, value: str) -> str:
        if value and not value.startswith("https://"):
            raise ValueError("patient audio may only be sent over https://")
        return value

    @field_validator("BASE_DOMAIN")
    @classmethod
    def lower_domain(cls, value: str) -> str:
        return value.lower()

    @field_validator("JWT_SECRET_KEY")
    @classmethod
    def replace_public_secret(cls, value: str) -> str:
        # These values are in the public repository, so anyone could sign an admin token with them.
        if value in ("", "secret", "REPLACE ME"):
            logging.getLogger("uvicorn.error").warning(
                "JWT_SECRET_KEY is not set: using a random key, everyone must log in again after a restart"
            )
            return secrets.token_urlsafe(64)
        return value


@lru_cache
def get_config() -> Config:
    return Config()
