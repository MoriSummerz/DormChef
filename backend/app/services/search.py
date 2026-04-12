from fastapi import Depends
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.models.ingredient import KitchenIngredient
from app.models.recipe import Recipe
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


def _recipe_to_schema(recipe: Recipe) -> RecipeOut:
    ingredients = [
        RecipeIngredientOut(name=item.name, amount=item.amount, optional=item.optional)
        for item in recipe.ingredients
    ]
    return RecipeOut(
        id=recipe.id,
        title=recipe.title,
        description=recipe.description,
        time_minutes=recipe.time_minutes,
        effort=recipe.effort,
        author=recipe.author,
        tags=recipe.tags,
        ingredients=ingredients,
        steps=recipe.steps,
        created_at=recipe.created_at,
    )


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
        self.recipe_catalog_override = recipes

    def _get_recipe_catalog(self) -> list[RecipeOut]:
        if self.recipe_catalog_override is not None:
            return self.recipe_catalog_override

        recipes = (
            self.db.query(Recipe)
            .options(selectinload(Recipe.ingredients))
            .order_by(Recipe.created_at.desc(), Recipe.id.asc())
            .all()
        )
        return [_recipe_to_schema(recipe) for recipe in recipes]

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
        catalog: list[RecipeOut],
        have: set[str],
        excluded: set[str],
        max_missing: int,
        use_soon_items_by_name: dict[str, str],
    ) -> list[SearchResult]:
        matches: list[SearchResult] = []
        for recipe in catalog:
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
        catalog = self._get_recipe_catalog()
        have, excluded = self._collect_query_state(body)
        ranked_results = self._match_recipes(
            catalog=catalog,
            have=have,
            excluded=excluded,
            max_missing=body.max_missing,
            use_soon_items_by_name={},
        )
        return SearchResponse(results=ranked_results[:body.limit])

    def search_from_kitchen(self, body: FromKitchenRequest) -> FromKitchenResponse:
        catalog = self._get_recipe_catalog()
        have, excluded, use_soon_items_by_name = self._collect_kitchen_state()
        filtered_matches = self._match_recipes(
            catalog=catalog,
            have=have,
            excluded=excluded,
            max_missing=body.max_missing,
            use_soon_items_by_name=use_soon_items_by_name,
        )
        all_matches = self._match_recipes(
            catalog=catalog,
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
from fastapi import Depends
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.models.ingredient import KitchenIngredient
from app.models.recipe import Recipe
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


def _recipe_to_schema(recipe: Recipe) -> RecipeOut:
    ingredients = [
        RecipeIngredientOut(name=item.name, amount=item.amount, optional=item.optional)
        for item in recipe.ingredients
    ]
    return RecipeOut(
        id=recipe.id,
        title=recipe.title,
        description=recipe.description,
        time_minutes=recipe.time_minutes,
        effort=recipe.effort,
        author=recipe.author,
        tags=recipe.tags,
        ingredients=ingredients,
        steps=recipe.steps,
        created_at=recipe.created_at,
    )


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
        self.recipe_catalog_override = recipes

    def _get_recipe_catalog(self) -> list[RecipeOut]:
        if self.recipe_catalog_override is not None:
            return self.recipe_catalog_override

        recipes = (
            self.db.query(Recipe)
            .options(selectinload(Recipe.ingredients))
            .order_by(Recipe.created_at.desc(), Recipe.id.asc())
            .all()
        )
        return [_recipe_to_schema(recipe) for recipe in recipes]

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
        catalog: list[RecipeOut],
        have: set[str],
        excluded: set[str],
        max_missing: int,
        use_soon_items_by_name: dict[str, str],
    ) -> list[SearchResult]:
        matches: list[SearchResult] = []
        for recipe in catalog:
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
        catalog = self._get_recipe_catalog()
        have, excluded = self._collect_query_state(body)
        ranked_results = self._match_recipes(
            catalog=catalog,
            have=have,
            excluded=excluded,
            max_missing=body.max_missing,
            use_soon_items_by_name={},
        )
        return SearchResponse(results=ranked_results[:body.limit])

    def search_from_kitchen(self, body: FromKitchenRequest) -> FromKitchenResponse:
        catalog = self._get_recipe_catalog()
        have, excluded, use_soon_items_by_name = self._collect_kitchen_state()
        filtered_matches = self._match_recipes(
            catalog=catalog,
            have=have,
            excluded=excluded,
            max_missing=body.max_missing,
            use_soon_items_by_name=use_soon_items_by_name,
        )
        all_matches = self._match_recipes(
            catalog=catalog,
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
