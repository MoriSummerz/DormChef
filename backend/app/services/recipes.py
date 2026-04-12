from fastapi import Depends
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.models.recipe import Recipe, RecipeIngredient
from app.schemas.recipe import RecipeCreate, RecipeIngredientOut, RecipeOut, RecipePage


class RecipeNotFound(Exception):
    pass


class InvalidCursor(Exception):
    pass


def _normalize_text(value: str) -> str:
    return " ".join(value.strip().lower().split())


def _to_recipe_out(recipe: Recipe) -> RecipeOut:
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


class RecipeService:
    def __init__(self, db: Session = Depends(get_db)) -> None:
        self.db = db

    def create_recipe(self, body: RecipeCreate) -> RecipeOut:
        recipe = Recipe(
            title=body.title.strip(),
            description=body.description,
            time_minutes=body.time_minutes,
            effort=body.effort,
            author=body.author,
            tags=[tag.strip() for tag in body.tags if tag.strip()],
            steps=body.steps,
        )
        self.db.add(recipe)
        self.db.flush()

        for position, ingredient in enumerate(body.ingredients):
            recipe_ingredient = RecipeIngredient(
                recipe_id=recipe.id,
                position=position,
                name=ingredient.name.strip(),
                amount=ingredient.amount,
                optional=ingredient.optional,
            )
            self.db.add(recipe_ingredient)

        self.db.commit()
        self.db.refresh(recipe)
        return self.get_recipe(recipe.id)

    def get_recipe(self, recipe_id: str) -> RecipeOut:
        recipe = (
            self.db.query(Recipe)
            .options(selectinload(Recipe.ingredients))
            .filter_by(id=recipe_id)
            .first()
        )
        if not recipe:
            raise RecipeNotFound(recipe_id)
        return _to_recipe_out(recipe)

    def list_recipes(
        self,
        q: str | None,
        tag: str | None,
        limit: int,
        cursor: str | None,
    ) -> RecipePage:
        offset = self._parse_cursor(cursor)
        recipes = (
            self.db.query(Recipe)
            .options(selectinload(Recipe.ingredients))
            .order_by(Recipe.created_at.desc(), Recipe.id.asc())
            .all()
        )

        filtered = self._apply_filters(recipes, q=q, tag=tag)
        page_items = filtered[offset : offset + limit]
        next_offset = offset + limit
        next_cursor = str(next_offset) if next_offset < len(filtered) else None
        return RecipePage(items=[_to_recipe_out(recipe) for recipe in page_items], next_cursor=next_cursor)

    def _parse_cursor(self, cursor: str | None) -> int:
        if cursor is None:
            return 0
        value = cursor.strip()
        if not value:
            return 0
        if not value.isdigit():
            raise InvalidCursor(cursor)
        return int(value)

    def _apply_filters(
        self,
        recipes: list[Recipe],
        q: str | None,
        tag: str | None,
    ) -> list[Recipe]:
        result = recipes
        if q:
            result = self._filter_by_query(result, q)
        if tag:
            result = self._filter_by_tag(result, tag)
        return result

    def _filter_by_query(self, recipes: list[Recipe], q: str) -> list[Recipe]:
        q_value = _normalize_text(q)
        if not q_value:
            return recipes

        filtered: list[Recipe] = []
        for recipe in recipes:
            fields: list[str] = [recipe.title, recipe.description]
            fields.extend(recipe.tags)
            fields.extend(ingredient.name for ingredient in recipe.ingredients)
            searchable_text = " ".join(_normalize_text(value) for value in fields if value)
            if q_value in searchable_text:
                filtered.append(recipe)
        return filtered

    def _filter_by_tag(self, recipes: list[Recipe], tag: str) -> list[Recipe]:
        tag_value = _normalize_text(tag)
        if not tag_value:
            return recipes

        filtered: list[Recipe] = []
        for recipe in recipes:
            normalized_tags = {_normalize_text(item) for item in recipe.tags if item}
            if tag_value in normalized_tags:
                filtered.append(recipe)
        return filtered
