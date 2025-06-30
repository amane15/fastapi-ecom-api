from fastapi import APIRouter, status, HTTPException
from schemas.cart import (
    CreateCartResponse,
    CartResponse,
    CartItemResponse,
    CartItemBody,
)
from core.dependancies import DBDep
from models.cart import Cart, CartItem
from models.product import Product
from sqlalchemy import select
from sqlalchemy.orm import selectinload


router = APIRouter(prefix="/cart", tags=["Cart", "CartItem"])


@router.post(
    "/", response_model=CreateCartResponse, status_code=status.HTTP_201_CREATED
)
async def create_cart(db: DBDep):
    cart = Cart()

    db.add(cart)
    await db.commit()
    await db.refresh(cart)

    return cart


@router.get("/{id}", response_model=CartResponse, status_code=status.HTTP_200_OK)
async def get_cart(id: int, db: DBDep):
    result = await db.execute(
        select(Cart)
        .where(Cart.id == id)
        .options(selectinload(Cart.items).selectinload(CartItem.product))
    )

    cart = result.scalar_one_or_none()

    if not cart:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Cart does not exist."
        )

    return cart


@router.post(
    "/{id}/cartitem/",
    response_model=CartResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_item(id: int, body: CartItemBody, db: DBDep):
    result = await db.execute(select(Cart).where(Cart.id == id))
    cart = result.scalar_one_or_none()

    if not cart:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Cart does not exist."
        )

    result = await db.execute(select(Product).where(Product.id == body.product_id))
    product = result.scalar_one_or_none()

    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Product does not exist."
        )

    existing_item = next(
        (item for item in cart.items if item.product_id == body.product_id), None
    )

    if existing_item:
        existing_item.quantity += body.quantity
    else:
        cart_item = CartItem(
            product=product,
            cart=cart,
            quantity=body.quantity,
        )
        db.add(cart_item)
        cart.items.append(cart_item)

    await db.commit()
    await db.refresh(cart)

    return cart


@router.get(
    "/{cart_id}/cartitem/{item_id}",
    response_model=CartItemResponse,
    status_code=status.HTTP_200_OK,
)
async def get_cart_item(cart_id: int, item_id: int, db: DBDep):
    result = await db.execute(
        select(CartItem)
        .where(CartItem.id == item_id, CartItem.cart_id == cart_id)
        .options(selectinload(CartItem.product))
    )

    item = result.scalar_one_or_none()

    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cart item does not exist for this cart.",
        )

    return item


@router.delete("/{cart_id}/cartitem/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_cart_item(cart_id: int, item_id: int, db: DBDep):
    result = await db.execute(
        select(CartItem)
        .where(CartItem.id == item_id, CartItem.cart_id == cart_id)
        .options(selectinload(CartItem.product))
    )

    item = result.scalar_one_or_none()

    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cart item does not exist for this cart.",
        )

    await db.delete(item)
    await db.commit()

    return


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_cart(id: int, db: DBDep):
    result = await db.execute(select(Cart).where(Cart.id == id))
    cart = result.scalar_one_or_none()

    if not cart:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Cart does not exist"
        )

    await db.delete(cart)
    await db.commit()

    return
