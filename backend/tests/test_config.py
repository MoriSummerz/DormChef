import pytest

from app.core.config import Settings


def test_settings_accept_sync_postgres_database_url() -> None:
    settings = Settings(
        database_url="postgresql+psycopg2://postgres:postgres@localhost:5432/dormchef",
    )
    assert settings.database_url == "postgresql+psycopg2://postgres:postgres@localhost:5432/dormchef"


def test_settings_reject_asyncpg_database_url() -> None:
    with pytest.raises(ValueError):
        Settings(
            database_url="postgresql+asyncpg://postgres:postgres@localhost:5432/dormchef",
        )
