from datetime import datetime, timezone

from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.ingredient import KitchenIngredient
from app.schemas.recipe import RecipeIngredientOut, RecipeOut
from app.schemas.search import (
    FromKitchenRequest,
    FromKitchenResponse,
    LeverageBuy,
    SearchByIngredientsRequest,
    SearchResponse,
    SearchResult,
)

STAPLES = {"salt", "pepper", "water"}
PLURAL_EXCEPTIONS = {
    "eggs": "egg",
    "tomatoes": "tomato",
    "potatoes": "potato",
}
ALIASES = {
    "scallion": "green onion",
    "scallions": "green onion",
}


def _singularize_token(token: str) -> str:
    if token in PLURAL_EXCEPTIONS:
        return PLURAL_EXCEPTIONS[token]
    if len(token) > 3 and token.endswith("ies"):
        return f"{token[:-3]}y"
    if len(token) > 3 and token.endswith("oes"):
        return token[:-2]
    if len(token) > 2 and token.endswith("s") and not token.endswith("ss"):
        return token[:-1]
    return token


def _normalize(name: str) -> str:
    cleaned = " ".join(name.strip().lower().strip(".,;:!?").split())
    if not cleaned:
        return ""
    normalized = " ".join(_singularize_token(token) for token in cleaned.split(" "))
    return ALIASES.get(normalized, normalized)


def normalize_ingredient_name(name: str) -> str:
    return _normalize(name)


def _seed_recipes() -> list[RecipeOut]:
    created_at = datetime(2026, 4, 5, 12, 0, tzinfo=timezone.utc)
    return [
        RecipeOut(
            id="r1",
            title="Shakshuka",
            description="Eggs poached in a warm tomato and pepper sauce.",
            time_minutes=25,
            effort="easy",
            author="DormChef",
            tags=["breakfast", "one-pan", "vegetarian"],
            ingredients=[
                RecipeIngredientOut(name="Eggs", amount="3–4", optional=False),
                RecipeIngredientOut(name="Tomatoes", amount="3, diced", optional=False),
                RecipeIngredientOut(name="Onion", amount="1, chopped", optional=False),
                RecipeIngredientOut(name="Garlic", amount="2 cloves", optional=False),
                RecipeIngredientOut(name="Olive oil", amount="2 tbsp", optional=False),
                RecipeIngredientOut(name="Paprika", amount="1 tsp", optional=False),
                RecipeIngredientOut(name="Cumin", amount="1/2 tsp", optional=False),
                RecipeIngredientOut(name="Salt", amount=None, optional=False),
                RecipeIngredientOut(name="Pepper", amount=None, optional=False),
                RecipeIngredientOut(name="Bread", amount="to serve", optional=True),
            ],
            steps=["Warm oil.", "Cook vegetables.", "Poach eggs."],
            created_at=created_at,
        ),
        RecipeOut(
            id="r2",
            title="Spinach & yogurt flatbread",
            description="Quick rescue for tired spinach and leftover yogurt.",
            time_minutes=12,
            effort="easy",
            author="Amina",
            tags=["rescue", "vegetarian", "quick"],
            ingredients=[
                RecipeIngredientOut(name="Spinach", amount="big handful", optional=False),
                RecipeIngredientOut(name="Yogurt", amount="3 tbsp", optional=False),
                RecipeIngredientOut(name="Garlic", amount="1 clove, grated", optional=False),
                RecipeIngredientOut(name="Olive oil", amount="1 tbsp", optional=False),
                RecipeIngredientOut(name="Tortillas", amount="1, large", optional=False),
                RecipeIngredientOut(name="Salt", amount=None, optional=False),
            ],
            steps=["Cook spinach.", "Assemble flatbread.", "Toast."],
            created_at=created_at,
        ),
        RecipeOut(
            id="r3",
            title="One-pot garlic pasta",
            description="Pasta, garlic and olive oil.",
            time_minutes=15,
            effort="easy",
            author="DormChef",
            tags=["pasta", "pantry"],
            ingredients=[
                RecipeIngredientOut(name="Pasta", amount="100 g", optional=False),
                RecipeIngredientOut(name="Garlic", amount="3 cloves, sliced", optional=False),
                RecipeIngredientOut(name="Olive oil", amount="3 tbsp", optional=False),
                RecipeIngredientOut(name="Salt", amount=None, optional=False),
                RecipeIngredientOut(name="Pepper", amount=None, optional=False),
                RecipeIngredientOut(
                    name="Cheddar",
                    amount="grated, to finish",
                    optional=True,
                ),
            ],
            steps=["Boil pasta.", "Prepare garlic oil.", "Mix."],
            created_at=created_at,
        ),
        RecipeOut(
            id="r4",
            title="Black bean rice bowl",
            description="Cumin-warm black beans over rice.",
            time_minutes=20,
            effort="easy",
            author="Rafa",
            tags=["pantry", "vegetarian"],
            ingredients=[
                RecipeIngredientOut(name="Rice", amount="1 cup", optional=False),
                RecipeIngredientOut(name="Black beans", amount="1 can", optional=False),
                RecipeIngredientOut(name="Onion", amount="half, diced", optional=False),
                RecipeIngredientOut(name="Garlic", amount="1 clove", optional=False),
                RecipeIngredientOut(name="Cumin", amount="1 tsp", optional=False),
                RecipeIngredientOut(name="Olive oil", amount="1 tbsp", optional=False),
                RecipeIngredientOut(name="Lemon", amount="half, to squeeze", optional=True),
                RecipeIngredientOut(name="Salt", amount=None, optional=False),
            ],
            steps=["Cook rice.", "Cook beans.", "Serve together."],
            created_at=created_at,
        ),
        RecipeOut(
            id="r5",
            title="Eggy bread",
            description="Bread soaked in egg and milk, then pan-fried.",
            time_minutes=10,
            effort="easy",
            author="DormChef",
            tags=["breakfast", "rescue"],
            ingredients=[
                RecipeIngredientOut(name="Bread", amount="2 slices", optional=False),
                RecipeIngredientOut(name="Eggs", amount="1", optional=False),
                RecipeIngredientOut(name="Milk", amount="3 tbsp", optional=False),
                RecipeIngredientOut(name="Butter", amount="1 tbsp", optional=False),
                RecipeIngredientOut(name="Salt", amount=None, optional=False),
            ],
            steps=["Mix egg and milk.", "Soak bread.", "Fry."],
            created_at=created_at,
        ),
        RecipeOut(
            id="r6",
            title="Tomato-onion omelette",
            description="Three eggs, soft tomatoes, and onion.",
            time_minutes=10,
            effort="easy",
            author="DormChef",
            tags=["breakfast", "quick"],
            ingredients=[
                RecipeIngredientOut(name="Eggs", amount="3", optional=False),
                RecipeIngredientOut(name="Tomatoes", amount="1, diced", optional=False),
                RecipeIngredientOut(name="Onion", amount="a few slices", optional=False),
                RecipeIngredientOut(name="Butter", amount="1 tsp", optional=False),
                RecipeIngredientOut(name="Salt", amount=None, optional=False),
                RecipeIngredientOut(name="Pepper", amount=None, optional=False),
            ],
            steps=["Beat eggs.", "Cook vegetables.", "Cook omelette."],
            created_at=created_at,
        ),
        RecipeOut(
            id="r7",
            title="Quesadilla, any cheese",
            description="Tortilla, cheese, hot pan.",
            time_minutes=8,
            effort="easy",
            author="DormChef",
            tags=["quick", "snack"],
            ingredients=[
                RecipeIngredientOut(name="Tortillas", amount="2", optional=False),
                RecipeIngredientOut(name="Cheddar", amount="grated", optional=False),
                RecipeIngredientOut(name="Butter", amount="1 tsp", optional=True),
            ],
            steps=["Assemble.", "Cook both sides.", "Serve."],
            created_at=created_at,
        ),
    ]


def _sort_matches(results: list[SearchResult]) -> list[SearchResult]:
    return sorted(
        results,
        key=lambda result: (
            len(result.missing),
            -len(result.uses_soon_items),
            result.recipe.time_minutes,
        ),
    )


def _build_match(
    recipe: RecipeOut,
    have: set[str],
    excluded: set[str],
    use_soon_items_by_name: dict[str, str],
) -> SearchResult | None:
    for ingredient in recipe.ingredients:
        if _normalize(ingredient.name) in excluded:
            return None

    matched: list[str] = []
    missing: list[str] = []
    uses_soon_items: list[str] = []

    for ingredient in recipe.ingredients:
        if ingredient.optional:
            continue
        normalized_name = _normalize(ingredient.name)
        if normalized_name in STAPLES or normalized_name in have:
            matched.append(ingredient.name)
            use_soon_name = use_soon_items_by_name.get(normalized_name)
            if use_soon_name and use_soon_name not in uses_soon_items:
                uses_soon_items.append(use_soon_name)
        else:
            missing.append(ingredient.name)

    required_count = len(matched) + len(missing)
    match_pct = 1.0 if required_count == 0 else len(matched) / required_count
    return SearchResult(
        recipe=recipe,
        matched=matched,
        missing=missing,
        match_pct=match_pct,
        uses_soon_items=uses_soon_items,
    )


def _collect_leverage_buys(matches: list[SearchResult], limit: int = 4) -> list[LeverageBuy]:
    counts: dict[str, int] = {}
    display_names: dict[str, str] = {}

    for match in matches:
        if len(match.missing) == 0 or len(match.missing) > 3:
            continue
        for missing_name in match.missing:
            normalized = _normalize(missing_name)
            counts[normalized] = counts.get(normalized, 0) + 1
            display_names.setdefault(normalized, missing_name)

    ranked = sorted(counts.items(), key=lambda item: (-item[1], display_names[item[0]]))
    return [
        LeverageBuy(name=display_names[normalized], unlocks=unlocks)
        for normalized, unlocks in ranked[:limit]
    ]


class SearchService:
    def __init__(
        self,
        db: Session = Depends(get_db),
        recipes: list[RecipeOut] | None = None,
    ) -> None:
        self.db = db
        self.recipe_catalog = recipes if recipes is not None else _seed_recipes()

    def _collect_query_state(self, body: SearchByIngredientsRequest) -> tuple[set[str], set[str]]:
        have: set[str] = set()
        excluded: set[str] = set()

        for ingredient_name in body.have:
            normalized_name = _normalize(ingredient_name)
            if normalized_name:
                have.add(normalized_name)

        for ingredient_name in body.exclude:
            normalized_name = _normalize(ingredient_name)
            if normalized_name:
                excluded.add(normalized_name)

        return have, excluded

    def _collect_kitchen_state(self) -> tuple[set[str], set[str], dict[str, str]]:
        kitchen_items = self.db.query(KitchenIngredient).all()
        have: set[str] = set()
        excluded: set[str] = set()
        use_soon_items_by_name: dict[str, str] = {}

        for item in kitchen_items:
            normalized_name = _normalize(item.name)
            if not normalized_name:
                continue
            if item.state == "excluded":
                excluded.add(normalized_name)
                continue
            if item.state == "out":
                continue

            have.add(normalized_name)
            if item.state == "use_soon":
                use_soon_items_by_name[normalized_name] = item.name

        return have, excluded, use_soon_items_by_name

    def _match_recipes(
        self,
        have: set[str],
        excluded: set[str],
        max_missing: int,
        use_soon_items_by_name: dict[str, str],
    ) -> list[SearchResult]:
        matches: list[SearchResult] = []
        for recipe in self.recipe_catalog:
            match = _build_match(
                recipe=recipe,
                have=have,
                excluded=excluded,
                use_soon_items_by_name=use_soon_items_by_name,
            )
            if not match:
                continue
            if len(match.missing) > max_missing:
                continue
            matches.append(match)
        return _sort_matches(matches)

    def search_by_ingredients(self, body: SearchByIngredientsRequest) -> SearchResponse:
        have, excluded = self._collect_query_state(body)
        ranked_results = self._match_recipes(
            have=have,
            excluded=excluded,
            max_missing=body.max_missing,
            use_soon_items_by_name={},
        )
        return SearchResponse(results=ranked_results[:body.limit])

    def search_from_kitchen(self, body: FromKitchenRequest) -> FromKitchenResponse:
        have, excluded, use_soon_items_by_name = self._collect_kitchen_state()
        filtered_matches = self._match_recipes(
            have=have,
            excluded=excluded,
            max_missing=body.max_missing,
            use_soon_items_by_name=use_soon_items_by_name,
        )
        all_matches = self._match_recipes(
            have=have,
            excluded=excluded,
            max_missing=99,
            use_soon_items_by_name=use_soon_items_by_name,
        )
        return FromKitchenResponse(
            results=filtered_matches[:body.limit],
            leverage_buys=_collect_leverage_buys(all_matches),
        )


def get_search_service(db: Session = Depends(get_db)) -> SearchService:
    return SearchService(db=db)
