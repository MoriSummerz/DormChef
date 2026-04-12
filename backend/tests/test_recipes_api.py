from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app


def _build_client() -> TestClient:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    testing_session_local = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = testing_session_local()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    client._engine = engine  # type: ignore[attr-defined]
    return client


def _cleanup_client(client: TestClient) -> None:
    app.dependency_overrides.clear()
    engine = client._engine  # type: ignore[attr-defined]
    Base.metadata.drop_all(bind=engine)
    engine.dispose()
    client.close()


def _payload(title: str, tags: list[str], ingredients: list[str]) -> dict:
    return {
        "title": title,
        "description": f"{title} description",
        "time_minutes": 20,
        "effort": "easy",
        "author": "Tester",
        "tags": tags,
        "ingredients": [{"name": name, "amount": "1", "optional": False} for name in ingredients],
        "steps": ["Step 1", "Step 2"],
    }


def test_create_and_get_recipe_roundtrip() -> None:
    client = _build_client()
    try:
        create_response = client.post(
            "/api/recipes",
            json=_payload(
                title="Garlic Pasta",
                tags=["quick", "pantry"],
                ingredients=["Pasta", "Garlic", "Olive oil"],
            ),
        )
        assert create_response.status_code == 201
        created = create_response.json()
        assert created["title"] == "Garlic Pasta"
        assert created["tags"] == ["quick", "pantry"]
        assert [item["name"] for item in created["ingredients"]] == ["Pasta", "Garlic", "Olive oil"]

        recipe_id = created["id"]
        get_response = client.get(f"/api/recipes/{recipe_id}")
        assert get_response.status_code == 200
        fetched = get_response.json()
        assert fetched["id"] == recipe_id
        assert fetched["title"] == "Garlic Pasta"
    finally:
        _cleanup_client(client)


def test_list_recipes_supports_query_tag_and_pagination() -> None:
    client = _build_client()
    try:
        client.post(
            "/api/recipes",
            json=_payload(
                title="Tomato Soup",
                tags=["vegetarian", "warm"],
                ingredients=["Tomatoes", "Onion", "Water"],
            ),
        )
        client.post(
            "/api/recipes",
            json=_payload(
                title="Garlic Rice",
                tags=["quick"],
                ingredients=["Rice", "Garlic", "Salt"],
            ),
        )
        client.post(
            "/api/recipes",
            json=_payload(
                title="Bean Bowl",
                tags=["vegetarian"],
                ingredients=["Beans", "Rice", "Cumin"],
            ),
        )

        page_one = client.get("/api/recipes", params={"limit": 2})
        assert page_one.status_code == 200
        page_one_body = page_one.json()
        assert len(page_one_body["items"]) == 2
        assert page_one_body["next_cursor"] is not None

        page_two = client.get(
            "/api/recipes",
            params={"limit": 2, "cursor": page_one_body["next_cursor"]},
        )
        assert page_two.status_code == 200
        page_two_body = page_two.json()
        assert len(page_two_body["items"]) == 1
        assert page_two_body["next_cursor"] is None

        q_match = client.get("/api/recipes", params={"q": "garlic"})
        assert q_match.status_code == 200
        q_items = q_match.json()["items"]
        assert len(q_items) == 1
        assert q_items[0]["title"] == "Garlic Rice"

        tag_match = client.get("/api/recipes", params={"tag": "VEGETARIAN"})
        assert tag_match.status_code == 200
        titles = {item["title"] for item in tag_match.json()["items"]}
        assert titles == {"Tomato Soup", "Bean Bowl"}
    finally:
        _cleanup_client(client)


def test_invalid_cursor_returns_400() -> None:
    client = _build_client()
    try:
        response = client.get("/api/recipes", params={"cursor": "oops"})
        assert response.status_code == 400
        assert response.json()["detail"] == "Malformed cursor"
    finally:
        _cleanup_client(client)


def test_get_recipe_returns_404_for_unknown_id() -> None:
    client = _build_client()
    try:
        response = client.get("/api/recipes/unknown-recipe-id")
        assert response.status_code == 404
        assert response.json()["detail"] == "Recipe not found"
    finally:
        _cleanup_client(client)
