import os

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.core.database import get_db
from app.main import app

POSTGRES_TEST_DATABASE_URL = os.getenv("POSTGRES_TEST_DATABASE_URL")

pytestmark = pytest.mark.skipif(
    not POSTGRES_TEST_DATABASE_URL,
    reason="POSTGRES_TEST_DATABASE_URL is not configured",
)


def _alembic_config(database_url: str) -> Config:
    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", database_url)
    config.attributes["database_url"] = database_url
    return config


@pytest.fixture
def postgres_client() -> TestClient:
    engine = create_engine(POSTGRES_TEST_DATABASE_URL)

    with engine.begin() as connection:
        connection.execute(text("DROP TABLE IF EXISTS recipe_ingredients"))
        connection.execute(text("DROP TABLE IF EXISTS recipes"))
        connection.execute(text("DROP TABLE IF EXISTS kitchen_ingredients"))
        connection.execute(text("DROP TABLE IF EXISTS alembic_version"))

    command.upgrade(_alembic_config(POSTGRES_TEST_DATABASE_URL), "head")

    testing_session_local = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    def override_get_db():
        db = testing_session_local()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)

    try:
        yield client
    finally:
        app.dependency_overrides.clear()
        client.close()
        engine.dispose()


def test_postgres_recipe_and_kitchen_flow(postgres_client: TestClient) -> None:
    recipe_response = postgres_client.post(
        "/api/recipes",
        json={
            "title": "Dorm Pasta",
            "description": "Pantry pasta",
            "time_minutes": 15,
            "effort": "easy",
            "author": "Tester",
            "tags": ["quick", "pantry"],
            "ingredients": [
                {"name": "Pasta", "amount": "100 g", "optional": False},
                {"name": "Garlic", "amount": "2 cloves", "optional": False},
                {"name": "Olive oil", "amount": "2 tbsp", "optional": False},
            ],
            "steps": ["Boil pasta", "Cook garlic", "Combine"],
        },
    )
    assert recipe_response.status_code == 201

    add_ingredient = postgres_client.post(
        "/api/kitchen/ingredients",
        json={"name": "Pasta", "state": "in_stock", "category": "pantry"},
    )
    assert add_ingredient.status_code == 201

    postgres_client.post(
        "/api/kitchen/ingredients",
        json={"name": "Garlic", "state": "in_stock", "category": "produce"},
    )
    postgres_client.post(
        "/api/kitchen/ingredients",
        json={"name": "Olive oil", "state": "in_stock", "category": "pantry"},
    )

    recipes_response = postgres_client.get("/api/recipes")
    assert recipes_response.status_code == 200
    assert recipes_response.json()["items"][0]["title"] == "Dorm Pasta"

    from_kitchen_response = postgres_client.post("/api/search/from-kitchen", json={"max_missing": 0, "limit": 10})
    assert from_kitchen_response.status_code == 200
    assert from_kitchen_response.json()["results"][0]["recipe"]["title"] == "Dorm Pasta"
