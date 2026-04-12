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


def _recipe_payload(title: str, tags: list[str], ingredients: list[str]) -> dict:
    return {
        "title": title,
        "description": f"{title} description",
        "time_minutes": 20,
        "effort": "easy",
        "author": "E2E tester",
        "tags": tags,
        "ingredients": [{"name": name, "amount": "1", "optional": False} for name in ingredients],
        "steps": ["Step 1", "Step 2"],
    }


def test_e2e_recipe_list_and_search_flow() -> None:
    client = _build_client()
    try:
        create_recipe = client.post(
            "/api/recipes",
            json=_recipe_payload(
                title="Dorm Omelette",
                tags=["breakfast", "quick"],
                ingredients=["Eggs", "Tomatoes", "Onion", "Salt"],
            ),
        )
        assert create_recipe.status_code == 201
        recipe_id = create_recipe.json()["id"]

        create_flatbread = client.post(
            "/api/recipes",
            json=_recipe_payload(
                title="Spinach Yogurt Flatbread",
                tags=["rescue", "vegetarian"],
                ingredients=["Spinach", "Yogurt", "Garlic", "Olive oil", "Tortillas", "Salt"],
            ),
        )
        assert create_flatbread.status_code == 201

        by_id = client.get(f"/api/recipes/{recipe_id}")
        assert by_id.status_code == 200
        assert by_id.json()["title"] == "Dorm Omelette"

        by_q = client.get("/api/recipes", params={"q": "omelette"})
        assert by_q.status_code == 200
        assert len(by_q.json()["items"]) == 1

        by_tag = client.get("/api/recipes", params={"tag": "BREAKFAST"})
        assert by_tag.status_code == 200
        assert {item["title"] for item in by_tag.json()["items"]} == {"Dorm Omelette"}

        kitchen_items = [
            {"name": "Spinach", "state": "use_soon", "category": "produce"},
            {"name": "Yogurt", "state": "use_soon", "category": "dairy"},
            {"name": "Garlic", "state": "in_stock", "category": "produce"},
            {"name": "Olive oil", "state": "in_stock", "category": "pantry"},
            {"name": "Tortillas", "state": "out", "category": "pantry"},
        ]
        for item in kitchen_items:
            response = client.post("/api/kitchen/ingredients", json=item)
            assert response.status_code == 201

        from_kitchen = client.post("/api/search/from-kitchen", json={"max_missing": 2, "limit": 10})
        assert from_kitchen.status_code == 200
        from_kitchen_body = from_kitchen.json()
        assert from_kitchen_body["results"]
        top_result = from_kitchen_body["results"][0]
        assert top_result["recipe"]["title"] == "Spinach Yogurt Flatbread"
        assert top_result["missing"] == ["Tortillas"]
        assert top_result["uses_soon_items"] == ["Spinach", "Yogurt"]

        by_ingredients = client.post(
            "/api/search/by-ingredients",
            json={
                "have": ["eggs", "tomatoes", "onion", "garlic", "olive oil", "cumin"],
                "exclude": [],
                "max_missing": 1,
                "limit": 5,
            },
        )
        assert by_ingredients.status_code == 200
        body = by_ingredients.json()
        assert body["results"]
        assert all(len(item["missing"]) <= 1 for item in body["results"])
        assert body["results"][0]["recipe"]["title"] == "Dorm Omelette"
    finally:
        _cleanup_client(client)


def test_e2e_kitchen_upsert_patch_delete_affects_search() -> None:
    client = _build_client()
    try:
        create_recipe = client.post(
            "/api/recipes",
            json=_recipe_payload(
                title="Mushroom Toast",
                tags=["quick"],
                ingredients=["Mushrooms", "Bread", "Salt"],
            ),
        )
        assert create_recipe.status_code == 201

        add_first = client.post(
            "/api/kitchen/ingredients",
            json={"name": "Mushrooms", "state": "excluded", "category": "produce"},
        )
        assert add_first.status_code == 201
        ingredient_id = add_first.json()["id"]

        add_second = client.post(
            "/api/kitchen/ingredients",
            json={"name": " mushrooms ", "state": "in_stock", "category": "produce"},
        )
        assert add_second.status_code == 201
        assert add_second.json()["id"] == ingredient_id
        assert add_second.json()["state"] == "in_stock"

        list_items = client.get("/api/kitchen/ingredients")
        assert list_items.status_code == 200
        assert len(list_items.json()["items"]) == 1

        patch = client.patch(
            f"/api/kitchen/ingredients/{ingredient_id}",
            json={"state": "excluded"},
        )
        assert patch.status_code == 200
        assert patch.json()["state"] == "excluded"

        search_blocked = client.post(
            "/api/search/from-kitchen",
            json={"max_missing": 3, "limit": 20},
        )
        assert search_blocked.status_code == 200
        blocked_titles = {item["recipe"]["title"] for item in search_blocked.json()["results"]}
        assert "Mushroom Toast" not in blocked_titles

        delete = client.delete(f"/api/kitchen/ingredients/{ingredient_id}")
        assert delete.status_code == 204

        search_unblocked = client.post(
            "/api/search/from-kitchen",
            json={"max_missing": 99, "limit": 20},
        )
        assert search_unblocked.status_code == 200
        unblocked_titles = {item["recipe"]["title"] for item in search_unblocked.json()["results"]}
        assert "Mushroom Toast" in unblocked_titles
    finally:
        _cleanup_client(client)
