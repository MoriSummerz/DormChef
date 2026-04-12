from fastapi import APIRouter, Depends
from app.schemas.search import (
    FromKitchenRequest,
    FromKitchenResponse,
    SearchByIngredientsRequest,
    SearchResponse,
)
from app.services.search import SearchService, get_search_service

router = APIRouter()


@router.post("/by-ingredients", response_model=SearchResponse)
def search_by_ingredients(
    body: SearchByIngredientsRequest,
    svc: SearchService = Depends(get_search_service),
) -> SearchResponse:
    return svc.search_by_ingredients(body)


@router.post("/from-kitchen", response_model=FromKitchenResponse)
def search_from_kitchen(
    body: FromKitchenRequest = FromKitchenRequest(),
    svc: SearchService = Depends(get_search_service),
) -> FromKitchenResponse:
    return svc.search_from_kitchen(body)
