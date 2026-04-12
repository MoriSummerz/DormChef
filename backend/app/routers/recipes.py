from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.recipe import RecipeCreate, RecipeOut, RecipePage
from app.services.recipes import InvalidCursor, RecipeNotFound, RecipeService

router = APIRouter()


@router.get("", response_model=RecipePage)
def list_recipes(
    q: str | None = None,
    tag: str | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    cursor: str | None = None,
    db: Session = Depends(get_db),
) -> RecipePage:
    svc = RecipeService(db=db)
    try:
        return svc.list_recipes(q=q, tag=tag, limit=limit, cursor=cursor)
    except InvalidCursor:
        raise HTTPException(status_code=400, detail="Malformed cursor")


@router.post("", response_model=RecipeOut, status_code=201)
def create_recipe(body: RecipeCreate, db: Session = Depends(get_db)) -> RecipeOut:
    svc = RecipeService(db=db)
    return svc.create_recipe(body)


@router.get("/{recipe_id}", response_model=RecipeOut)
def get_recipe(recipe_id: str, db: Session = Depends(get_db)) -> RecipeOut:
    svc = RecipeService(db=db)
    try:
        return svc.get_recipe(recipe_id)
    except RecipeNotFound:
        raise HTTPException(status_code=404, detail="Recipe not found")
