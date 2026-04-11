from fastapi import APIRouter, Depends, HTTPException

from app.schemas.ingredient import IngredientCreate, IngredientOut, IngredientPatch, KitchenList
from app.services.kitchen import IngredientNotFound, KitchenService

router = APIRouter()


@router.get("/ingredients", response_model=KitchenList)
def list_ingredients(svc: KitchenService = Depends()) -> KitchenList:
    return KitchenList(items=svc.list_ingredients())


@router.post("/ingredients", response_model=IngredientOut, status_code=201)
def add_ingredient(body: IngredientCreate, svc: KitchenService = Depends()) -> IngredientOut:
    return svc.upsert_ingredient(body)


@router.patch("/ingredients/{ingredient_id}", response_model=IngredientOut)
def patch_ingredient(
    ingredient_id: str,
    body: IngredientPatch,
    svc: KitchenService = Depends(),
) -> IngredientOut:
    try:
        return svc.patch_ingredient(ingredient_id, body)
    except IngredientNotFound:
        raise HTTPException(status_code=404, detail="Ingredient not found")


@router.delete("/ingredients/{ingredient_id}", status_code=204)
def delete_ingredient(ingredient_id: str, svc: KitchenService = Depends()) -> None:
    try:
        svc.delete_ingredient(ingredient_id)
    except IngredientNotFound:
        raise HTTPException(status_code=404, detail="Ingredient not found")
