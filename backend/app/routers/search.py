from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.search import (
    FromKitchenRequest,
    FromKitchenResponse,
    SearchByIngredientsRequest,
    SearchResponse,
)

router = APIRouter()


@router.post("/by-ingredients", response_model=SearchResponse)
def search_by_ingredients(
    body: SearchByIngredientsRequest,
    db: Session = Depends(get_db),
) -> SearchResponse:
    # TODO: реализует Участник 2
    raise HTTPException(status_code=501, detail="Not implemented yet")


@router.post("/from-kitchen", response_model=FromKitchenResponse)
def search_from_kitchen(
    body: FromKitchenRequest = FromKitchenRequest(),
    db: Session = Depends(get_db),
) -> FromKitchenResponse:
    # TODO: реализует Участник 2
    raise HTTPException(status_code=501, detail="Not implemented yet")
