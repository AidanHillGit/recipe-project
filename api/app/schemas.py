from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    display_name: str = Field(min_length=1, max_length=50)


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    display_name: str
    created_at: datetime


class TagRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


TagName = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, to_lower=True, min_length=1, max_length=30
    ),
]


class IngredientCreate(BaseModel):
    quantity: float | None = Field(default=None, gt=0)
    unit: str | None = Field(default=None, max_length=20)
    name: str = Field(min_length=1, max_length=100)


class IngredientRead(IngredientCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    position: int


class StepCreate(BaseModel):
    text: str = Field(min_length=1, max_length=1000)


class StepRead(StepCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    position: int


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class RecipeCreate(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    ingredients: list[IngredientCreate] = Field(default_factory=list, max_length=100)
    steps: list[StepCreate] = Field(default_factory=list, max_length=100)
    description: str | None = None
    servings: int = Field(ge=1)
    total_minutes: int | None = Field(default=None, ge=1, le=1440)

    tags: list[TagName] = Field(default_factory=list, max_length=10)


class RecipeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    owner_id: int
    title: str
    photo_url: str | None
    ingredients: list[IngredientRead]
    steps: list[StepRead]
    description: str | None
    servings: int
    total_minutes: int | None
    created_at: datetime

    tags: list[TagRead]


class RecipeUpdate(BaseModel):
    title: str = Field(default=None, min_length=1, max_length=100)
    ingredients: list[IngredientCreate] = Field(default=None, max_length=100)
    steps: list[StepCreate] = Field(default=None, max_length=100)
    description: str | None = None
    servings: int = Field(default=None, ge=1)
    total_minutes: int | None = Field(default=None, ge=1, le=1440)

    tags: list[TagName] = Field(default=None, max_length=10)
