from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.config import settings
from app.deps import get_current_user, get_db
from app.models import Ingredient, Recipe, Step, Tag, User
from app.photos import MAX_UPLOAD_BYTES, delete_photo, save_photo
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


def get_or_create_tags(db: Session, owner_id: int, names: list[str]) -> list[Tag]:
    """Return the user's tags for these names, creating any that don't exist yet."""
    unique_names = list(dict.fromkeys(names))
    if not unique_names:
        return []

    query = select(Tag).where(Tag.owner_id == owner_id, Tag.name.in_(unique_names))
    found = {tag.name: tag for tag in db.scalars(query).all()}

    tags = []
    for name in unique_names:
        if name in found:
            tags.append(found[name])
        else:
            tags.append(Tag(owner_id=owner_id, name=name))
    return tags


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
        tags=get_or_create_tags(db, current_user.id, recipe_in.tags),
    )
    db.add(recipe)
    db.commit()
    db.refresh(recipe)
    return recipe


@router.get("", response_model=list[RecipeRead])
def list_recipes(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    tag: Annotated[str | None, Query(max_length=30)] = None,
):
    """Return the logged-in user's recipes, newest first."""
    query = (
        select(Recipe)
        .where(Recipe.owner_id == current_user.id)
        .options(
            selectinload(Recipe.ingredients),
            selectinload(Recipe.steps),
            selectinload(Recipe.tags),
        )
        .order_by(Recipe.created_at.desc())
    )

    if tag:
        tag_name = tag.strip().lower()
        query = query.where(Recipe.tags.any(Tag.name == tag_name))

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

    filename = recipe.photo_filename

    db.delete(recipe)
    db.commit()

    if filename:
        delete_photo(filename)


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

    changes = data.model_dump(
        exclude_unset=True, exclude={"ingredients", "steps", "tags"}
    )
    for field, value in changes.items():
        setattr(recipe, field, value)

    if data.ingredients is not None:
        recipe.ingredients = build_ingredients(data.ingredients)
    if data.steps is not None:
        recipe.steps = build_steps(data.steps)
    if data.tags is not None:
        recipe.tags = get_or_create_tags(db, current_user.id, data.tags)

    db.commit()
    db.refresh(recipe)
    return recipe


@router.put("/{recipe_id}/photo", response_model=RecipeRead)
def add_image_recipe(
    recipe_id: int,
    file: UploadFile,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    recipe = db.get(Recipe, recipe_id)
    if recipe is None or recipe.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found"
        )

    data = file.file.read(MAX_UPLOAD_BYTES + 1)

    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE, detail="Image is too large"
        )

    try:
        filename = save_photo(data)
    except Exception as err:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Not a valid image",
        ) from err

    old_filename = recipe.photo_filename
    recipe.photo_filename = filename
    db.commit()

    if old_filename:
        delete_photo(old_filename)

    db.refresh(recipe)
    return recipe


@router.get("/{recipe_id}/photo")
def read_recipe_photo(
    recipe_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    recipe = db.get(Recipe, recipe_id)
    if recipe is None or recipe.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found"
        )

    if recipe.photo_filename is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Photo not found"
        )

    filename = recipe.photo_filename
    path = settings.media_dir / filename

    return FileResponse(path, media_type="image/jpeg")


@router.delete("/{recipe_id}/photo", status_code=status.HTTP_204_NO_CONTENT)
def delete_recipe_photo(
    recipe_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    """Remove the photo from one of the logged-in user's recipes."""
    recipe = db.get(Recipe, recipe_id)
    if recipe is None or recipe.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found"
        )

    filename = recipe.photo_filename
    recipe.photo_filename = None
    db.commit()

    if filename:
        delete_photo(filename)
