from pydantic import BaseModel, ConfigDict
from typing import Optional


class CategoryResponse(BaseModel):
    id: int
    name: str
    version: int

    model_config = ConfigDict(from_attributes=True)


class CategoryListResponse(BaseModel):
    total: int
    limit: int
    offset: int
    has_previous: bool
    has_next: bool
    categories: list[CategoryResponse]


class CreateCategoryBody(BaseModel):
    name: str

    model_config = ConfigDict(extra="forbid")


class UpdateCategoryBody(BaseModel):
    name: Optional[str] = None
    version: int

    model_config = ConfigDict(extra="forbid")
