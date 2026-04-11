from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

IngredientState = Literal["in_stock", "low", "use_soon", "out", "excluded"]
IngredientCategory = Literal["produce", "dairy", "pantry", "protein", "frozen", "other"]


class IngredientCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    state: IngredientState
    category: IngredientCategory = "other"
    amount: str | None = Field(default=None, max_length=50)
    use_by_days: int | None = Field(default=None, ge=0, le=365)


class IngredientPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    state: IngredientState | None = None
    category: IngredientCategory | None = None
    amount: str | None = Field(default=None, max_length=50)
    use_by_days: int | None = Field(default=None, ge=0, le=365)


class IngredientOut(BaseModel):
    id: str
    name: str
    state: IngredientState
    category: IngredientCategory
    amount: str | None
    use_by_days: int | None
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class KitchenList(BaseModel):
    items: list[IngredientOut]
