from pydantic import BaseModel, ConfigDict
from decimal import Decimal


class CreateOrderBody(BaseModel):
    cart_id: int


class ProductInOrderResponse(BaseModel):
    name: str
    description: str


class OrderItemResponse(BaseModel):
    id: int
    product_id: int
    product: ProductInOrderResponse
    quantity: int
    item_total: Decimal


class OrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    status: str
    payment_status: str
    items: list[OrderItemResponse]
    order_total: Decimal


class CreateOrderItemBody(BaseModel):
    order_id: int
    product_id: int
    quantity: int
    price: Decimal


class CreateOrderItemResponse(BaseModel):
    id: int
    order_id: int
    product_id: int
    product: ProductInOrderResponse
    price: Decimal
    quantity: int
