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


def _catalog_normalization_and_ranking() -> list[RecipeOut]:
    created_at = _ts()
    return [
        RecipeOut(
            id="pasta",
            title="Pasta",
            description="",
            time_minutes=5,
            effort="easy",
            author=None,
            tags=[],
            ingredients=[
                RecipeIngredientOut(name="Pasta", amount=None, optional=False),
                RecipeIngredientOut(name="Garlic", amount=None, optional=False),
                RecipeIngredientOut(name="Olive oil", amount=None, optional=False),
                RecipeIngredientOut(name="Salt", amount=None, optional=False),
            ],
            steps=["Mix."],
            created_at=created_at,
        ),
        RecipeOut(
            id="omelette",
            title="Omelette",
            description="",
            time_minutes=10,
            effort="easy",
            author=None,
            tags=[],
            ingredients=[
                RecipeIngredientOut(name="Eggs", amount=None, optional=False),
                RecipeIngredientOut(name="Tomatoes", amount=None, optional=False),
                RecipeIngredientOut(name="Onion", amount=None, optional=False),
                RecipeIngredientOut(name="Salt", amount=None, optional=False),
            ],
            steps=["Cook."],
            created_at=created_at,
        ),
        RecipeOut(
            id="shak",
            title="Shakshuka",
            description="",
            time_minutes=25,
            effort="easy",
            author=None,
            tags=[],
            ingredients=[
                RecipeIngredientOut(name="Eggs", amount=None, optional=False),
                RecipeIngredientOut(name="Tomatoes", amount=None, optional=False),
                RecipeIngredientOut(name="Onion", amount=None, optional=False),
                RecipeIngredientOut(name="Garlic", amount=None, optional=False),
                RecipeIngredientOut(name="Olive oil", amount=None, optional=False),
                RecipeIngredientOut(name="Cumin", amount=None, optional=False),
                RecipeIngredientOut(name="Paprika", amount=None, optional=False),
                RecipeIngredientOut(name="Salt", amount=None, optional=False),
            ],
            steps=["Simmer."],
            created_at=created_at,
        ),
    ]


def test_search_by_ingredients_handles_normalization_and_ranking(db: Session) -> None:
    svc = SearchService(db=db, recipes=_catalog_normalization_and_ranking())

    response = svc.search_by_ingredients(
        SearchByIngredientsRequest(
            have=["  EGGS ", "tomatoes", "onions", "garlic", "olive oil", "cumin", "pasta"],
            exclude=[],
            max_missing=1,
            limit=10,
        )
    )

    assert [result.recipe.title for result in response.results] == [
        "Pasta",
        "Omelette",
        "Shakshuka",
    ]
    assert any("Onion" in result.matched for result in response.results)
    assert all(len(result.missing) <= 1 for result in response.results)


def _catalog_exclude() -> list[RecipeOut]:
    created_at = _ts()
    return [
        RecipeOut(
            id="with-tortilla",
            title="With tortilla",
            description="",
            time_minutes=10,
            effort="easy",
            author=None,
            tags=[],
            ingredients=[
                RecipeIngredientOut(name="Tortillas", amount=None, optional=False),
                RecipeIngredientOut(name="Salt", amount=None, optional=False),
            ],
            steps=["Toast."],
            created_at=created_at,
        ),
        RecipeOut(
            id="no-tortilla",
            title="No tortilla",
            description="",
            time_minutes=10,
            effort="easy",
            author=None,
            tags=[],
            ingredients=[
                RecipeIngredientOut(name="Cheddar", amount=None, optional=False),
                RecipeIngredientOut(name="Salt", amount=None, optional=False),
            ],
            steps=["Melt."],
            created_at=created_at,
        ),
    ]


def test_search_by_ingredients_exclude_is_hard_filter(db: Session) -> None:
    svc = SearchService(db=db, recipes=_catalog_exclude())

    response = svc.search_by_ingredients(
        SearchByIngredientsRequest(
            have=["tortillas", "cheddar", "spinach", "yogurt", "garlic", "olive oil"],
            exclude=["TORTILLA"],
            max_missing=99,
            limit=20,
        )
    )

    titles = {result.recipe.title for result in response.results}
    assert "With tortilla" not in titles
    assert "No tortilla" in titles


def _catalog_kitchen_and_leverage() -> list[RecipeOut]:
    created_at = _ts()
    return [
        RecipeOut(
            id="wrap-a",
            title="Wrap A",
            description="",
            time_minutes=12,
            effort="easy",
            author=None,
            tags=[],
            ingredients=[
                RecipeIngredientOut(name="Spinach", amount=None, optional=False),
                RecipeIngredientOut(name="Yogurt", amount=None, optional=False),
                RecipeIngredientOut(name="Garlic", amount=None, optional=False),
                RecipeIngredientOut(name="Olive oil", amount=None, optional=False),
                RecipeIngredientOut(name="Tortillas", amount=None, optional=False),
                RecipeIngredientOut(name="Salt", amount=None, optional=False),
            ],
            steps=["Assemble."],
            created_at=created_at,
        ),
        RecipeOut(
            id="wrap-b",
            title="Wrap B",
            description="",
            time_minutes=12,
            effort="easy",
            author=None,
            tags=[],
            ingredients=[
                RecipeIngredientOut(name="Spinach", amount=None, optional=False),
                RecipeIngredientOut(name="Yogurt", amount=None, optional=False),
                RecipeIngredientOut(name="Garlic", amount=None, optional=False),
                RecipeIngredientOut(name="Olive oil", amount=None, optional=False),
                RecipeIngredientOut(name="Tortillas", amount=None, optional=False),
                RecipeIngredientOut(name="Salt", amount=None, optional=False),
            ],
            steps=["Assemble."],
            created_at=created_at,
        ),
        RecipeOut(
            id="blocked-3-missing",
            title="Blocked three missing",
            description="",
            time_minutes=20,
            effort="easy",
            author=None,
            tags=[],
            ingredients=[
                RecipeIngredientOut(name="Spinach", amount=None, optional=False),
                RecipeIngredientOut(name="Yogurt", amount=None, optional=False),
                RecipeIngredientOut(name="Tortillas", amount=None, optional=False),
                RecipeIngredientOut(name="Lemon", amount=None, optional=False),
                RecipeIngredientOut(name="Paprika", amount=None, optional=False),
                RecipeIngredientOut(name="Salt", amount=None, optional=False),
            ],
            steps=["Mix."],
            created_at=created_at,
        ),
    ]


def test_search_from_kitchen_uses_soon_and_leverage_buys(db: Session) -> None:
    _add_kitchen_item(db, "Spinach", "use_soon")
    _add_kitchen_item(db, "Yogurt", "use_soon")
    _add_kitchen_item(db, "Garlic", "in_stock")
    _add_kitchen_item(db, "Olive oil", "in_stock")
    _add_kitchen_item(db, "Tortillas", "out")
    _add_kitchen_item(db, "Mushrooms", "excluded")
    db.commit()

    svc = SearchService(db=db, recipes=_catalog_kitchen_and_leverage())
    response = svc.search_from_kitchen(FromKitchenRequest(max_missing=3, limit=20))

    wrap = next(result for result in response.results if result.recipe.id == "wrap-a")
    assert wrap.missing == ["Tortillas"]
    assert wrap.uses_soon_items == ["Spinach", "Yogurt"]
    assert any(item.name == "Tortillas" and item.unlocks >= 2 for item in response.leverage_buys)


def _catalog_max_missing_zero() -> list[RecipeOut]:
    created_at = _ts()
    return [
        RecipeOut(
            id="pasta-perfect",
            title="Pasta perfect",
            description="",
            time_minutes=15,
            effort="easy",
            author=None,
            tags=[],
            ingredients=[
                RecipeIngredientOut(name="Pasta", amount=None, optional=False),
                RecipeIngredientOut(name="Garlic", amount=None, optional=False),
                RecipeIngredientOut(name="Olive oil", amount=None, optional=False),
                RecipeIngredientOut(name="Salt", amount=None, optional=False),
            ],
            steps=["Mix."],
            created_at=created_at,
        ),
        RecipeOut(
            id="pasta-needs-cheese",
            title="Pasta needs cheese",
            description="",
            time_minutes=15,
            effort="easy",
            author=None,
            tags=[],
            ingredients=[
                RecipeIngredientOut(name="Pasta", amount=None, optional=False),
                RecipeIngredientOut(name="Garlic", amount=None, optional=False),
                RecipeIngredientOut(name="Olive oil", amount=None, optional=False),
                RecipeIngredientOut(name="Cheddar", amount=None, optional=False),
                RecipeIngredientOut(name="Salt", amount=None, optional=False),
            ],
            steps=["Mix."],
            created_at=created_at,
        ),
    ]


def test_search_by_ingredients_respects_max_missing_zero(db: Session) -> None:
    svc = SearchService(db=db, recipes=_catalog_max_missing_zero())

    response = svc.search_by_ingredients(
        SearchByIngredientsRequest(
            have=["pasta", "garlic", "olive oil"],
            max_missing=0,
            limit=20,
        )
    )

    assert [result.recipe.title for result in response.results] == ["Pasta perfect"]
    assert all(result.match_pct == 1.0 for result in response.results)


def test_normalize_ingredient_name_handles_plurals_aliases_and_whitespace() -> None:
    assert normalize_ingredient_name("  EGGS ") == "egg"
    assert normalize_ingredient_name("tomatoes") == "tomato"
    assert normalize_ingredient_name("potatoes") == "potato"
    assert normalize_ingredient_name("berries") == "berry"
    assert normalize_ingredient_name("mangoes") == "mango"
    assert normalize_ingredient_name("scallions") == "green onion"
    assert normalize_ingredient_name("  Green   Onions. ") == "green onion"
    assert normalize_ingredient_name("   ") == ""


def test_search_by_ingredients_applies_limit_and_optional_does_not_block(db: Session) -> None:
    catalog = [
        _recipe("a", "Recipe A", 5, required=["Eggs", "Salt"], optional=["Paprika"]),
        _recipe("b", "Recipe B", 8, required=["Eggs", "Salt"]),
        _recipe("c", "Recipe C", 10, required=["Eggs", "Salt"]),
    ]
    svc = SearchService(db=db, recipes=catalog)

    response = svc.search_by_ingredients(
        SearchByIngredientsRequest(have=["eggs"], max_missing=0, limit=2)
    )

    assert [item.recipe.id for item in response.results] == ["a", "b"]
    assert all(item.match_pct == 1.0 for item in response.results)


def test_search_by_ingredients_only_optional_recipe_gets_match_pct_one(db: Session) -> None:
    svc = SearchService(
        db=db,
        recipes=[_recipe("opt", "Optional-only", 7, required=[], optional=["Cheese"])],
    )

    response = svc.search_by_ingredients(
        SearchByIngredientsRequest(have=["nothing"], max_missing=0, limit=10)
    )

    assert len(response.results) == 1
    assert response.results[0].missing == []
    assert response.results[0].matched == []
    assert response.results[0].match_pct == 1.0


def test_search_from_kitchen_ranking_uses_soon_then_time(db: Session) -> None:
    _add_kitchen_item(db, "Eggs", "in_stock")
    _add_kitchen_item(db, "Onion", "in_stock")
    _add_kitchen_item(db, "Tomatoes", "use_soon")
    _add_kitchen_item(db, "Milk", "use_soon")
    db.commit()

    catalog = [
        _recipe("r1", "One use-soon", 20, required=["Eggs", "Tomatoes"]),
        _recipe("r2", "Two use-soon", 30, required=["Tomatoes", "Milk"]),
        _recipe("r3", "No use-soon", 5, required=["Eggs", "Onion"]),
    ]
    svc = SearchService(db=db, recipes=catalog)

    response = svc.search_from_kitchen(FromKitchenRequest(max_missing=0, limit=10))

    assert [item.recipe.id for item in response.results] == ["r2", "r1", "r3"]
    assert response.results[0].uses_soon_items == ["Tomatoes", "Milk"]


def test_search_from_kitchen_ignores_out_and_excluded_items(db: Session) -> None:
    _add_kitchen_item(db, "Mushrooms", "excluded")
    _add_kitchen_item(db, "Cheese", "out")
    _add_kitchen_item(db, "Eggs", "in_stock")
    db.commit()

    catalog = [
        _recipe("blocked", "Blocked", 10, required=["Mushrooms", "Eggs"]),
        _recipe("needs-out", "Needs Out", 10, required=["Cheese", "Eggs"]),
        _recipe("ok", "OK", 10, required=["Eggs", "Salt"]),
    ]
    svc = SearchService(db=db, recipes=catalog)

    response = svc.search_from_kitchen(FromKitchenRequest(max_missing=2, limit=10))
    ids = [item.recipe.id for item in response.results]

    assert "blocked" not in ids
    assert "needs-out" in ids
    assert "ok" in ids


def test_search_from_kitchen_leverage_buys_sorted_and_limited(db: Session) -> None:
    _add_kitchen_item(db, "Eggs", "in_stock")
    db.commit()

    catalog = [
        _recipe("a", "A", 10, required=["Eggs", "Lemon"]),
        _recipe("b", "B", 10, required=["Eggs", "Lemon"]),
        _recipe("c", "C", 10, required=["Eggs", "Tomatoes"]),
        _recipe("d", "D", 10, required=["Eggs", "Paprika"]),
        _recipe("e", "E", 10, required=["Eggs", "Basil"]),
        _recipe("f", "F", 10, required=["Eggs", "Garlic"]),
    ]
    svc = SearchService(db=db, recipes=catalog)

    response = svc.search_from_kitchen(FromKitchenRequest(max_missing=3, limit=10))

    assert [item.name for item in response.leverage_buys] == [
        "Lemon",
        "Basil",
        "Garlic",
        "Paprika",
    ]
    assert [item.unlocks for item in response.leverage_buys] == [2, 1, 1, 1]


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
    db.add(
        RecipeIngredient(
            recipe_id=recipe.id,
            position=0,
            name="Eggs",
            amount="2",
            optional=False,
        )
    )
    db.commit()

    svc = SearchService(db=db)
    response = svc.search_by_ingredients(
        SearchByIngredientsRequest(have=["eggs"], max_missing=0, limit=10)
    )
    assert [item.recipe.id for item in response.results] == ["db-recipe"]


def test_search_from_kitchen_skips_blank_item_names(db: Session) -> None:
    _add_kitchen_item(db, "   ", "in_stock")
    _add_kitchen_item(db, "Eggs", "in_stock")
    db.commit()
    svc = SearchService(db=db, recipes=[_recipe("ok", "OK", 10, required=["Eggs"])])

    response = svc.search_from_kitchen(FromKitchenRequest(max_missing=0, limit=10))

    assert [item.recipe.id for item in response.results] == ["ok"]


def test_get_search_service_factory_returns_search_service(db: Session) -> None:
    svc = get_search_service(db=db)
    assert isinstance(svc, SearchService)
