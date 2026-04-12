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


# ── GET /api/kitchen/ingredients ──────────────────────────────────────────────

def test_list_ingredients_empty() -> None:
    client = _build_client()
    try:
        response = client.get("/api/kitchen/ingredients")
        assert response.status_code == 200
        assert response.json() == {"items": []}
    finally:
        _cleanup_client(client)


def test_list_ingredients_returns_added_items() -> None:
    client = _build_client()
    try:
        client.post("/api/kitchen/ingredients", json={"name": "Eggs", "state": "in_stock"})
        client.post("/api/kitchen/ingredients", json={"name": "Spinach", "state": "use_soon"})

        response = client.get("/api/kitchen/ingredients")
        assert response.status_code == 200
        names = {item["name"] for item in response.json()["items"]}
        assert names == {"Eggs", "Spinach"}
    finally:
        _cleanup_client(client)


# ── POST /api/kitchen/ingredients ─────────────────────────────────────────────

def test_add_ingredient_returns_201_with_all_fields() -> None:
    client = _build_client()
    try:
        response = client.post(
            "/api/kitchen/ingredients",
            json={"name": "Tomato", "state": "in_stock", "category": "produce", "amount": "3", "use_by_days": 5},
        )
        assert response.status_code == 201
        body = response.json()
        assert body["name"] == "Tomato"
        assert body["state"] == "in_stock"
        assert body["category"] == "produce"
        assert body["amount"] == "3"
        assert body["use_by_days"] == 5
        assert "id" in body
        assert "updated_at" in body
    finally:
        _cleanup_client(client)


def test_add_ingredient_upserts_on_same_normalized_name() -> None:
    client = _build_client()
    try:
        first = client.post("/api/kitchen/ingredients", json={"name": "Eggs", "state": "in_stock"})
        assert first.status_code == 201
        first_id = first.json()["id"]

        second = client.post("/api/kitchen/ingredients", json={"name": " eggs ", "state": "use_soon"})
        assert second.status_code == 201
        assert second.json()["id"] == first_id
        assert second.json()["state"] == "use_soon"

        items = client.get("/api/kitchen/ingredients").json()["items"]
        assert len(items) == 1
    finally:
        _cleanup_client(client)


def test_add_ingredient_missing_required_field_returns_422() -> None:
    client = _build_client()
    try:
        response = client.post("/api/kitchen/ingredients", json={"name": "Butter"})
        assert response.status_code == 422
    finally:
        _cleanup_client(client)


def test_add_ingredient_invalid_state_returns_422() -> None:
    client = _build_client()
    try:
        response = client.post("/api/kitchen/ingredients", json={"name": "Butter", "state": "moldy"})
        assert response.status_code == 422
    finally:
        _cleanup_client(client)


# ── PATCH /api/kitchen/ingredients/{id} ───────────────────────────────────────

def test_patch_ingredient_updates_state() -> None:
    client = _build_client()
    try:
        created = client.post("/api/kitchen/ingredients", json={"name": "Milk", "state": "in_stock"}).json()

        response = client.patch(f"/api/kitchen/ingredients/{created['id']}", json={"state": "low"})
        assert response.status_code == 200
        assert response.json()["state"] == "low"
        assert response.json()["name"] == "Milk"
    finally:
        _cleanup_client(client)


def test_patch_ingredient_partial_leaves_other_fields() -> None:
    client = _build_client()
    try:
        created = client.post(
            "/api/kitchen/ingredients",
            json={"name": "Rice", "state": "in_stock", "amount": "2 kg", "category": "pantry"},
        ).json()

        response = client.patch(f"/api/kitchen/ingredients/{created['id']}", json={"state": "low"})
        assert response.status_code == 200
        assert response.json()["amount"] == "2 kg"
        assert response.json()["category"] == "pantry"
    finally:
        _cleanup_client(client)


def test_patch_ingredient_unknown_id_returns_404() -> None:
    client = _build_client()
    try:
        response = client.patch("/api/kitchen/ingredients/nonexistent", json={"state": "out"})
        assert response.status_code == 404
        assert response.json()["detail"] == "Ingredient not found"
    finally:
        _cleanup_client(client)


# ── DELETE /api/kitchen/ingredients/{id} ──────────────────────────────────────

def test_delete_ingredient_returns_204() -> None:
    client = _build_client()
    try:
        created = client.post("/api/kitchen/ingredients", json={"name": "Garlic", "state": "in_stock"}).json()

        response = client.delete(f"/api/kitchen/ingredients/{created['id']}")
        assert response.status_code == 204

        items = client.get("/api/kitchen/ingredients").json()["items"]
        assert items == []
    finally:
        _cleanup_client(client)


def test_delete_ingredient_unknown_id_returns_404() -> None:
    client = _build_client()
    try:
        response = client.delete("/api/kitchen/ingredients/nonexistent")
        assert response.status_code == 404
        assert response.json()["detail"] == "Ingredient not found"
    finally:
        _cleanup_client(client)


def test_delete_removes_only_target_ingredient() -> None:
    client = _build_client()
    try:
        a = client.post("/api/kitchen/ingredients", json={"name": "Onion", "state": "in_stock"}).json()
        client.post("/api/kitchen/ingredients", json={"name": "Pepper", "state": "in_stock"})

        client.delete(f"/api/kitchen/ingredients/{a['id']}")

        items = client.get("/api/kitchen/ingredients").json()["items"]
        assert len(items) == 1
        assert items[0]["name"] == "Pepper"
    finally:
        _cleanup_client(client)
