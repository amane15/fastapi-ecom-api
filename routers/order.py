from fastapi import APIRouter, status, HTTPException
from schemas.order import (
    CreateOrderBody,
    OrderResponse,
    CreateOrderItemBody,
    CreateOrderItemResponse,
)
from core.dependancies import DBDep
from models.cart import Cart, CartItem
from models.order import Order, OrderItem
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from decimal import Decimal

router = APIRouter(prefix="/order", tags=["Order", "OrderItem"])


def prepare_order_response(order: Order):
    order_items = []
    order_total = Decimal("0.00")
    for item in order.items:
        item_total = item.price * item.quantity
        order_total += item_total

        order_items.append(
            {
                "id": item.id,
                "product_id": item.product_id,
                "product": {
                    "name": item.product.name,
                    "price": item.product.price,
                    "description": item.product.description,
                },
                "quantity": item.quantity,
                "item_total": item_total,
            }
        )

    response = {
        "id": order.id,
        "user_id": order.user_id,
        "status": order.status,
        "payment_status": order.payment_status,
        "items": order_items,
        "order_total": order_total,
    }

    return response


@router.post("/", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
async def create_order(body: CreateOrderBody, db: DBDep):
    result = await db.execute(
        select(Cart)
        .where(Cart.id == body.cart_id)
        .options(selectinload(Cart.items).selectinload(CartItem.product))
    )

    cart = result.scalar_one_or_none()

    if not cart:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Cart does not exist."
        )

    order_items = []
    for item in cart.items:
        order_item = OrderItem(
            product_id=item.product_id,
            quantity=item.quantity,
            price=item.product.price,
        )
        order_items.append(order_item)

    order = Order(user_id=1, items=order_items)

    db.add(order)
    await db.commit()
    await db.refresh(order)

    result = await db.execute(
        select(Order)
        .where(Order.id == order.id)
        .options(selectinload(Order.items).selectinload(OrderItem.product))
    )

    order = result.scalar_one()

    order_response = prepare_order_response(order)

    return order_response


@router.get("/{id}", response_model=OrderResponse, status_code=status.HTTP_200_OK)
async def get_cart(id: int, db: DBDep):
    result = await db.execute(
        select(Order)
        .where(Order.id == id)
        .options(selectinload(Order.items).selectinload(OrderItem.product))
    )
    order = result.scalar_one_or_none()

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="order does not exist"
        )

    order_response = prepare_order_response(order)
    return order_response


@router.post(
    "/{order_id}/orderitem/",
    response_model=CreateOrderItemResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_order_item(order_id: int, body: CreateOrderItemBody, db: DBDep):
    result = await db.execute(
        select(Order)
        .where(Order.id == order_id)
        .options(selectinload(Order.items).selectinload(OrderItem.product))
    )

    order = result.scalar_one_or_none()

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="order does not exist"
        )

    existing_item = next(
        (item for item in order.items if item.product_id == body.product_id), None
    )

    if existing_item:
        existing_item.quantity += body.quantity
        await db.commit()
        await db.refresh(existing_item)
        item_id = existing_item.id
    else:
        new_item = OrderItem(
            order_id=order_id,
            product_id=body.product_id,
            quantity=body.quantity,
            price=body.price,
        )
        db.add(new_item)
        await db.commit()
        await db.refresh(new_item)
        item_id = new_item.id

    result = await db.execute(
        select(OrderItem)
        .where(OrderItem.id == item_id)
        .options(selectinload(OrderItem.product))
    )

    item = result.scalar_one()

    return item


@router.get(
    "/{order_id}/orderitem/{orderitem_id}",
    response_model=CreateOrderItemResponse,
    status_code=status.HTTP_200_OK,
)
async def get_orderitem(order_id: int, orderitem_id: int, db: DBDep):
    result = await db.execute(select(Order).where(Order.id == order_id))
    order = result.scalar_one_or_none()

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="order does not exist"
        )

    result = await db.execute(
        select(OrderItem).where(Order.id == order_id, OrderItem.id == orderitem_id)
    )
    order_item = result.scalar_one_or_none()
    if not order_item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="order item does not exist"
        )

    return order_item


@router.delete(
    "/{order_id}/orderitem/{orderitem_id}", status_code=status.HTTP_204_NO_CONTENT
)
async def delete_orderitem(order_id: int, orderitem_id: int, db: DBDep):
    result = await db.execute(select(Order).where(Order.id == order_id))
    order = result.scalar_one_or_none()

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="order does not exist"
        )

    result = await db.execute(
        select(OrderItem).where(Order.id == order_id, OrderItem.id == orderitem_id)
    )
    order_item = result.scalar_one_or_none()

    if not order_item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="order item does not exist"
        )

    await db.delete(order_item)
    await db.commit()

    return


@router.delete("/{order_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_order(order_id: int, db: DBDep):
    result = await db.execute(select(Order).where(Order.id == order_id))
    order = result.scalar_one_or_none()

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="order does not exist"
        )

    await db.delete(order)
    await db.commit()

    return
