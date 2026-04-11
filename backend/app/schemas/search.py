from pydantic import BaseModel, Field

from app.schemas.recipe import RecipeOut


class SearchByIngredientsRequest(BaseModel):
    have: list[str] = Field(min_length=1, max_length=50)
    exclude: list[str] = Field(default_factory=list, max_length=50)
    max_missing: int = Field(default=99, ge=0, le=99)
    limit: int = Field(default=20, ge=1, le=100)


class SearchResult(BaseModel):
    recipe: RecipeOut
    matched: list[str]
    missing: list[str]
    match_pct: float
    uses_soon_items: list[str]


class SearchResponse(BaseModel):
    results: list[SearchResult]


class FromKitchenRequest(BaseModel):
    max_missing: int = Field(default=3, ge=0, le=99)
    limit: int = Field(default=30, ge=1, le=100)


class LeverageBuy(BaseModel):
    name: str
    unlocks: int


class FromKitchenResponse(BaseModel):
    results: list[SearchResult]
    leverage_buys: list[LeverageBuy]
