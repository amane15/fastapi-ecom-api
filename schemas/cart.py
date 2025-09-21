from pydantic import BaseModel, ConfigDict
from typing import Optional


class CreateCartResponse(BaseModel):
    id: int
    version: int

    model_config = ConfigDict(from_attributes=True)


class ProductInCartResponse(BaseModel):
    id: int
    name: str
    description: str
    price: float

    model_config = ConfigDict(from_attributes=True)


class CartItemProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    product: ProductInCartResponse
    quantity: int


class CartItemResponse(BaseModel):
    id: int
    cart_id: int
    product: ProductInCartResponse


class CartResponse(BaseModel):
    id: int
    items: list[CartItemProductResponse]
    version: int


class CartItemBody(BaseModel):
    product_id: int
    quantity: int
