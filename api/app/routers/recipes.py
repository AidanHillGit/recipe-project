from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.deps import get_current_user, get_db
from app.models import Ingredient, Recipe, Step, User
from app.schemas import (
    IngredientCreate,
    RecipeCreate,
    RecipeRead,
    RecipeUpdate,
    StepCreate,
)

router = APIRouter(prefix="/recipes", tags=["recipes"])


def build_ingredients(items: list[IngredientCreate]) -> list[Ingredient]:
    """Turn request ingredients into rows, numbered in the order sent."""
    return [Ingredient(position=i, **item.model_dump()) for i, item in enumerate(items)]


def build_steps(items: list[StepCreate]) -> list[Step]:
    """Turn request steps into rows, numbered in the order sent."""
    return [Step(position=i, text=item.text) for i, item in enumerate(items)]


@router.post("", status_code=status.HTTP_201_CREATED, response_model=RecipeRead)
def create_recipe(
    recipe_in: RecipeCreate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    """Create a recipe owned by the logged-in user."""
    recipe = Recipe(
        title=recipe_in.title,
        description=recipe_in.description,
        ingredients=build_ingredients(recipe_in.ingredients),
        steps=build_steps(recipe_in.steps),
        servings=recipe_in.servings,
        total_minutes=recipe_in.total_minutes,
        owner_id=current_user.id,
    )
    db.add(recipe)
    db.commit()
    db.refresh(recipe)
    return recipe


@router.get("", response_model=list[RecipeRead])
def list_recipes(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    """Return the logged-in user's recipes, newest first."""
    query = (
        select(Recipe)
        .where(Recipe.owner_id == current_user.id)
        .options(selectinload(Recipe.ingredients), selectinload(Recipe.steps))
        .order_by(Recipe.created_at.desc())
    )
    recipes = db.scalars(query).all()
    return recipes


@router.get("/{recipe_id}", response_model=RecipeRead)
def read_recipe(
    recipe_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    """Return one of the logged-in user's recipes, or 404."""
    recipe = db.get(Recipe, recipe_id)
    if recipe is None or recipe.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found"
        )
    return recipe


@router.delete("/{recipe_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_recipe(
    recipe_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    """Delete one of the logged-in user's recipes, or 404."""
    recipe = db.get(Recipe, recipe_id)
    if recipe is None or recipe.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found"
        )
    db.delete(recipe)
    db.commit()


@router.patch("/{recipe_id}", response_model=RecipeRead)
def update_recipe(
    recipe_id: int,
    data: RecipeUpdate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    """Edit one of the logged-in user's recipes. Only the fields sent change."""
    recipe = db.get(Recipe, recipe_id)
    if recipe is None or recipe.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found"
        )

    changes = data.model_dump(exclude_unset=True, exclude={"ingredients", "steps"})
    for field, value in changes.items():
        setattr(recipe, field, value)

    if data.ingredients is not None:
        recipe.ingredients = build_ingredients(data.ingredients)
    if data.steps is not None:
        recipe.steps = build_steps(data.steps)

    db.commit()
    db.refresh(recipe)
    return recipe
