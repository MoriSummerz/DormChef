from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class RecipeIngredientIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    amount: str | None = Field(default=None, max_length=50)
    optional: bool = False


class RecipeIngredientOut(BaseModel):
    name: str
    amount: str | None
    optional: bool

    model_config = ConfigDict(from_attributes=True)


class RecipeCreate(BaseModel):
    title: str = Field(min_length=1, max_length=80)
    description: str = Field(default="", max_length=240)
    time_minutes: int = Field(gt=0, le=1440)
    effort: Literal["easy", "medium", "involved"]
    author: str | None = Field(default=None, max_length=100)
    tags: list[str] = Field(default_factory=list, max_length=20)
    ingredients: list[RecipeIngredientIn] = Field(min_length=1, max_length=50)
    steps: list[str] = Field(min_length=1, max_length=30)


class RecipeOut(BaseModel):
    id: str
    title: str
    description: str
    time_minutes: int
    effort: Literal["easy", "medium", "involved"]
    author: str | None
    tags: list[str]
    ingredients: list[RecipeIngredientOut]
    steps: list[str]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class RecipePage(BaseModel):
    items: list[RecipeOut]
    next_cursor: str | None = None
