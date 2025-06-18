from pydantic import BaseModel, ConfigDict, condecimal

from typing import Annotated, Optional

from decimal import Decimal

PriceType = Annotated[Decimal, condecimal(gt=0, max_digits=10, decimal_places=2)]


class Category(BaseModel):
    id: int
    name: str

    model_config = ConfigDict(from_attributes=True)


class ProductResponse(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    price: float
    stock: int
    categories: list[Category]
    version: int

    model_config = ConfigDict(from_attributes=True)


class ProductListResponse(BaseModel):
    total: int
    limit: int
    offset: int
    has_previous: bool
    has_next: bool
    products: list[ProductResponse]


class CreateProductBody(BaseModel):
    name: str
    description: Optional[str] = None
    price: PriceType
    stock: int | None = 0
    categories: list[int]


class UpdateProductBody(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    price: Optional[PriceType] = None
    stock: Optional[int] = None
    categories: Optional[list[int]] = None
    version: int

    model_config = ConfigDict(extra="forbid")
