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
from core.logger import logger


router = APIRouter(prefix="/cart", tags=["Cart", "CartItem"])


@router.post(
    "/", response_model=CreateCartResponse, status_code=status.HTTP_201_CREATED
)
async def create_cart(db: DBDep):
    logger.info("Cart creation starts")
    cart = Cart()

    db.add(cart)
    await db.commit()
    await db.refresh(cart)

    logger.info("Cart created successfully", extra={"cart_id": cart.id})

    return cart


@router.get("/{id}", response_model=CartResponse, status_code=status.HTTP_200_OK)
async def get_cart(id: int, db: DBDep):
    extra = {"cart_id": id}
    logger.info("Fetch cart by id starts", extra=extra)

    result = await db.execute(
        select(Cart)
        .where(Cart.id == id)
        .options(selectinload(Cart.items).selectinload(CartItem.product))
    )
    logger.debug("Executed cart lookup query", extra=extra)

    cart = result.scalar_one_or_none()

    if not cart:
        logger.warning("Cart does not exists", extra=extra)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Cart does not exist."
        )

    logger.info("Cart fetched successfully", extra=extra)
    return cart


@router.post(
    "/{id}/cartitem/",
    response_model=CartResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_item(id: int, body: CartItemBody, db: DBDep):
    extra = {
        "cartitem_id": id,
        "product_id": body.product_id,
        "quantity": body.quantity,
    }
    logger.info("Cart item addtion starts", extra=extra)

    result = await db.execute(select(Cart).where(Cart.id == id))
    logger.debug("Executed cart lookup query", extra=extra)
    cart = result.scalar_one_or_none()

    if not cart:
        logger.warning("Cart does not exist", extra=extra)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Cart does not exist."
        )

    result = await db.execute(select(Product).where(Product.id == body.product_id))
    logger.debug("Executed product lookup query", extra=extra)
    product = result.scalar_one_or_none()

    if not product:
        logger.warning("Product does not exist", extra=extra)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Product does not exist."
        )

    existing_item = next(
        (item for item in cart.items if item.product_id == body.product_id), None
    )

    if existing_item:
        existing_item.quantity += body.quantity
        extra.update({"item_id": existing_item.id})
        logger.info("Item already exist, incrementing quantity", extra=extra)
    else:
        cart_item = CartItem(
            product=product,
            cart=cart,
            quantity=body.quantity,
        )
        db.add(cart_item)
        cart.items.append(cart_item)
        logger.info("Item does not exist, adding...", extra=extra)

    await db.commit()
    await db.refresh(cart)

    logger.info("Added cart item successfully", extra=extra)

    return cart


@router.get(
    "/{cart_id}/cartitem/{item_id}",
    response_model=CartItemResponse,
    status_code=status.HTTP_200_OK,
)
async def get_cart_item(cart_id: int, item_id: int, db: DBDep):
    extra = {"cart_id": cart_id, "item_id": item_id}
    logger.info("Fetch cart item by id starts", extra=extra)

    result = await db.execute(
        select(CartItem)
        .where(CartItem.id == item_id, CartItem.cart_id == cart_id)
        .options(selectinload(CartItem.product))
    )
    logger.debug("Executed cart item query", extra=extra)

    item = result.scalar_one_or_none()

    if not item:
        logger.warning("Item does not exists", extra=extra)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cart item does not exist for this cart.",
        )

    logger.info("Fetched cart item successfully", extra=extra)

    return item


@router.delete("/{cart_id}/cartitem/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_cart_item(cart_id: int, item_id: int, db: DBDep):
    extra = {"cart_id": cart_id, "item_id": item_id}
    logger.info("Cart item deletion starts", extra=extra)

    result = await db.execute(
        select(CartItem)
        .where(CartItem.id == item_id, CartItem.cart_id == cart_id)
        .options(selectinload(CartItem.product))
    )
    logger.debug("Executed cart item lookup query", extra=extra)

    item = result.scalar_one_or_none()

    if not item:
        logger.warning("Cart item does not exist", extra=extra)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cart item does not exist for this cart.",
        )

    await db.delete(item)
    await db.commit()

    logger.info("Cart item deleted successfully", extra=extra)

    return


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_cart(id: int, db: DBDep):
    extra = {"cart_id": id}
    logger.info("Cart deletion starts", extra=extra)

    result = await db.execute(select(Cart).where(Cart.id == id))
    logger.debug("Executed cart lookup query", extra=extra)
    cart = result.scalar_one_or_none()

    if not cart:
        logger.warning("Cart does not exist", extra=extra)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Cart does not exist"
        )

    await db.delete(cart)
    await db.commit()

    logger.info("Cart delete successfully", extra=extra)

    return
