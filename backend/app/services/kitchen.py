import uuid
from datetime import datetime, timezone

from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.ingredient import KitchenIngredient
from app.schemas.ingredient import IngredientCreate, IngredientPatch


class IngredientNotFound(Exception):
    pass


def _normalize(name: str) -> str:
    return name.strip().lower()


def _now() -> datetime:
    return datetime.now(timezone.utc)


class KitchenService:
    def __init__(self, db: Session = Depends(get_db)) -> None:
        self.db = db

    def list_ingredients(self) -> list[KitchenIngredient]:
        return self.db.query(KitchenIngredient).all()

    def upsert_ingredient(self, body: IngredientCreate) -> KitchenIngredient:
        normalized = _normalize(body.name)
        existing = self.db.query(KitchenIngredient).filter_by(normalized_name=normalized).first()

        if existing:
            existing.name = body.name
            existing.state = body.state
            existing.category = body.category
            existing.amount = body.amount
            existing.use_by_days = body.use_by_days
            existing.updated_at = _now()
            self.db.commit()
            self.db.refresh(existing)
            return existing

        item = KitchenIngredient(
            id=str(uuid.uuid4()),
            name=body.name,
            normalized_name=normalized,
            state=body.state,
            category=body.category,
            amount=body.amount,
            use_by_days=body.use_by_days,
            updated_at=_now(),
        )
        self.db.add(item)
        self.db.commit()
        self.db.refresh(item)
        return item

    def patch_ingredient(self, ingredient_id: str, body: IngredientPatch) -> KitchenIngredient:
        item = self.db.query(KitchenIngredient).filter_by(id=ingredient_id).first()
        if not item:
            raise IngredientNotFound(ingredient_id)

        updates = body.model_dump(exclude_unset=True)
        if "name" in updates:
            updates["normalized_name"] = _normalize(updates["name"])

        for field, value in updates.items():
            setattr(item, field, value)

        item.updated_at = _now()
        self.db.commit()
        self.db.refresh(item)
        return item

    def delete_ingredient(self, ingredient_id: str) -> None:
        item = self.db.query(KitchenIngredient).filter_by(id=ingredient_id).first()
        if not item:
            raise IngredientNotFound(ingredient_id)
        self.db.delete(item)
        self.db.commit()
