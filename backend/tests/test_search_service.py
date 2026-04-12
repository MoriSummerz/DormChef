from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.database import Base
from app.models.ingredient import KitchenIngredient
from app.models.recipe import Recipe, RecipeIngredient
from app.schemas.recipe import RecipeIngredientOut, RecipeOut
from app.schemas.search import FromKitchenRequest, SearchByIngredientsRequest
from app.services.search import SearchService, get_search_service, normalize_ingredient_name


def _ts() -> datetime:
    return datetime(2026, 4, 5, 12, 0, tzinfo=timezone.utc)


def _recipe(
    recipe_id: str,
    title: str,
    time_minutes: int,
    required: list[str],
    optional: list[str] | None = None,
) -> RecipeOut:
    optional = optional or []
    ingredients = [
        RecipeIngredientOut(name=name, amount=None, optional=False) for name in required
    ] + [RecipeIngredientOut(name=name, amount=None, optional=True) for name in optional]
    return RecipeOut(
        id=recipe_id,
        title=title,
        description="",
        time_minutes=time_minutes,
        effort="easy",
        author=None,
        tags=[],
        ingredients=ingredients,
        steps=["Cook."],
        created_at=_ts(),
    )


@pytest.fixture
def db() -> Session:
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = factory()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def _add_kitchen_item(
    db_session: Session,
    name: str,
    state: str,
    category: str = "other",
) -> None:
    db_session.add(
        KitchenIngredient(
            id=f"{normalize_ingredient_name(name)}-{state}",
            name=name,
            normalized_name=normalize_ingredient_name(name),
            state=state,
            category=category,
            amount=None,
            use_by_days=None,
            updated_at=datetime.now(timezone.utc),
        )
    )


def test_search_by_ingredients_handles_normalization_and_ranking(db: Session) -> None:
    catalog = [
        _recipe("pasta", "Pasta", 5, required=["Pasta", "Garlic", "Olive oil", "Salt"]),
        _recipe("omelette", "Omelette", 10, required=["Eggs", "Tomatoes", "Onion", "Salt"]),
        _recipe(
            "shak",
            "Shakshuka",
            25,
            required=["Eggs", "Tomatoes", "Onion", "Garlic", "Olive oil", "Cumin", "Paprika", "Salt"],
        ),
    ]
    svc = SearchService(db=db, recipes=catalog)

    response = svc.search_by_ingredients(
        SearchByIngredientsRequest(
            have=["  EGGS ", "tomatoes", "onions", "garlic", "olive oil", "cumin", "pasta"],
            exclude=[],
            max_missing=1,
            limit=10,
        )
    )

    assert [result.recipe.title for result in response.results] == ["Pasta", "Omelette", "Shakshuka"]


def test_search_by_ingredients_exclude_is_hard_filter(db: Session) -> None:
    svc = SearchService(
        db=db,
        recipes=[
            _recipe("with", "With tortilla", 10, required=["Tortillas", "Salt"]),
            _recipe("without", "No tortilla", 10, required=["Cheddar", "Salt"]),
        ],
    )
    response = svc.search_by_ingredients(
        SearchByIngredientsRequest(have=["tortillas", "cheddar"], exclude=["TORTILLA"], max_missing=99, limit=20)
    )
    titles = {result.recipe.title for result in response.results}
    assert "With tortilla" not in titles
    assert "No tortilla" in titles


def test_search_from_kitchen_uses_soon_and_leverage_buys(db: Session) -> None:
    _add_kitchen_item(db, "Spinach", "use_soon")
    _add_kitchen_item(db, "Yogurt", "use_soon")
    _add_kitchen_item(db, "Garlic", "in_stock")
    _add_kitchen_item(db, "Olive oil", "in_stock")
    _add_kitchen_item(db, "Tortillas", "out")
    db.commit()

    svc = SearchService(
        db=db,
        recipes=[
            _recipe("wrap-a", "Wrap A", 12, required=["Spinach", "Yogurt", "Garlic", "Olive oil", "Tortillas", "Salt"]),
            _recipe("wrap-b", "Wrap B", 12, required=["Spinach", "Yogurt", "Garlic", "Olive oil", "Tortillas", "Salt"]),
        ],
    )
    response = svc.search_from_kitchen(FromKitchenRequest(max_missing=3, limit=20))
    top = response.results[0]
    assert top.missing == ["Tortillas"]
    assert top.uses_soon_items == ["Spinach", "Yogurt"]
    assert response.leverage_buys[0].name == "Tortillas"


def test_search_by_ingredients_respects_max_missing_zero(db: Session) -> None:
    svc = SearchService(
        db=db,
        recipes=[
            _recipe("ok", "Pasta perfect", 15, required=["Pasta", "Garlic", "Olive oil", "Salt"]),
            _recipe("miss", "Pasta needs cheese", 15, required=["Pasta", "Garlic", "Olive oil", "Cheddar", "Salt"]),
        ],
    )
    response = svc.search_by_ingredients(
        SearchByIngredientsRequest(have=["pasta", "garlic", "olive oil"], max_missing=0, limit=20)
    )
    assert [result.recipe.id for result in response.results] == ["ok"]


def test_normalize_ingredient_name_handles_variants() -> None:
    assert normalize_ingredient_name("  EGGS ") == "egg"
    assert normalize_ingredient_name("tomatoes") == "tomato"
    assert normalize_ingredient_name("mangoes") == "mango"
    assert normalize_ingredient_name("scallions") == "green onion"
    assert normalize_ingredient_name("   ") == ""


def test_search_service_reads_catalog_from_database_without_override(db: Session) -> None:
    recipe = Recipe(
        id="db-recipe",
        title="DB recipe",
        description="from db",
        time_minutes=11,
        effort="easy",
        author="tester",
        tags=["db"],
        steps=["Cook."],
        created_at=_ts(),
    )
    db.add(recipe)
    db.add(RecipeIngredient(recipe_id=recipe.id, position=0, name="Eggs", amount="2", optional=False))
    db.commit()

    svc = SearchService(db=db)
    response = svc.search_by_ingredients(SearchByIngredientsRequest(have=["eggs"], max_missing=0, limit=10))
    assert [item.recipe.id for item in response.results] == ["db-recipe"]


def test_get_search_service_factory_returns_search_service(db: Session) -> None:
    svc = get_search_service(db=db)
    assert isinstance(svc, SearchService)
