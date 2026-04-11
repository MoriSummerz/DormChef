from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.recipe import RecipeCreate, RecipeOut, RecipePage

router = APIRouter()


@router.get("", response_model=RecipePage)
def list_recipes(
    q: str | None = None,
    tag: str | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    cursor: str | None = None,
    db: Session = Depends(get_db),
) -> RecipePage:
    # TODO: реализует Участник 1
    raise HTTPException(status_code=501, detail="Not implemented yet")


@router.post("", response_model=RecipeOut, status_code=201)
def create_recipe(body: RecipeCreate, db: Session = Depends(get_db)) -> RecipeOut:
    # TODO: реализует Участник 1
    raise HTTPException(status_code=501, detail="Not implemented yet")


@router.get("/{recipe_id}", response_model=RecipeOut)
def get_recipe(recipe_id: str, db: Session = Depends(get_db)) -> RecipeOut:
    # TODO: реализует Участник 1
    raise HTTPException(status_code=501, detail="Not implemented yet")
