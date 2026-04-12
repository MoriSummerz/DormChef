from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    @field_validator("database_url")
    @classmethod
    def validate_database_url(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("DATABASE_URL cannot be empty")
        if normalized.startswith("postgresql+asyncpg://"):
            raise ValueError("DATABASE_URL must use a synchronous PostgreSQL driver")
        if normalized.startswith(("sqlite://", "postgresql://", "postgresql+psycopg2://")):
            return normalized
        raise ValueError("DATABASE_URL must use sqlite:// or a synchronous PostgreSQL URL")


settings = Settings()
