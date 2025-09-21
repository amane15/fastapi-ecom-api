from fastapi import APIRouter, status, HTTPException
from schemas.product import (
    ProductResponse,
    CreateProductBody,
    UpdateProductBody,
    ProductListResponse,
)
from core.dependancies import DBDep
from sqlalchemy import select, func
from models.product import Product
from models.category import Category
from core.logger import logger
from dependencies import IsAdminDep

router = APIRouter(prefix="/products", tags=["Products"])


async def verify_categories(
    category_ids: list[int], db: DBDep
) -> tuple[list[int], list[Category]]:
    extra = {"category_ids": category_ids}
    logger.info("Categories verification starts", extra=extra)

    result = await db.execute(select(Category).where(Category.id.in_(category_ids)))
    logger.debug("Executed category lookup query", extra=extra)
    categories = result.scalars().all()

    found_cat_ids = {cat.id for cat in categories}
    ids = set(category_ids)
    missing_cat_ids = ids - found_cat_ids

    extra.update({"missing_category_ids": missing_cat_ids})
    logger.info("Category verification successfull", extra=extra)

    return missing_cat_ids, categories


@router.get("/", response_model=ProductListResponse, status_code=status.HTTP_200_OK)
async def products(db: DBDep, limit: int = 10, offset: int = 0):
    extra = {"limit": limit, "offset": offset}
    logger.info("Products fetching starts", extra=extra)

    total = await db.scalar(select(func.count()).select_from(Product))
    extra.update({"total_products": total})
    logger.debug("Executed products count query", extra=extra)

    result = await db.execute(
        select(Product).order_by(Product.id).limit(limit).offset(offset)
    )
    logger.debug("Executed products lookup query", extra=extra)
    products = result.scalars().all()

    logger.info("Fetched products successfully", extra=extra)

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "has_previous": offset > 0,
        "has_next": limit + offset < total,
        "products": products,
    }


@router.get("/{id}", response_model=ProductResponse, status_code=status.HTTP_200_OK)
async def get_product(id: int, db: DBDep):
    extra = {"product_id": id}
    logger.info("Product fetching starts", extra=extra)

    result = await db.execute(select(Product).where(Product.id == id))
    logger.debug("Executed product lookup query", extra=extra)
    product = result.scalar_one_or_none()

    if not product:
        logger.warning("Product does not exist", extra=extra)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with id {id} does not exist.",
        )

    logger.info("Product fetched successfully", extra=extra)

    return product


@router.post("/", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
async def create_product(_: IsAdminDep, body: CreateProductBody, db: DBDep):
    extra = {
        "name": body.name,
        "description": body.description,
        "price": body.price,
        "stock": body.stock,
        "categories": body.categories,
    }
    logger.info("Product creation starts", extra)

    missing_cat_ids, categories = await verify_categories(body.categories, db)

    if missing_cat_ids:
        logger.warning("Invalid categories found", extra=extra)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid category ids: {list(missing_cat_ids)}",
        )

    product = Product(
        name=body.name,
        description=body.description,
        price=body.price,
        stock=body.stock or 0,
        categories=categories,
    )

    db.add(product)
    await db.commit()
    await db.refresh(product)

    extra.update({"product_id": product.id})

    logger.info("Product created successfully", extra=extra)

    return product


@router.patch("/{id}", response_model=ProductResponse, status_code=status.HTTP_200_OK)
async def update_product(_: IsAdminDep, id: int, body: UpdateProductBody, db: DBDep):
    extra = {
        "name": body.name,
        "description": body.description,
        "price": body.price,
        "stock": body.stock,
        "categories": body.categories,
        "product_id": id,
    }
    logger.info("Product updation starts", extra=extra)
    result = await db.execute(select(Product).where(Product.id == id))
    logger.debug("Executed product lookup query", extra=extra)
    product = result.scalar_one_or_none()

    if not product:
        logger.warning("Product does not exist", extra=extra)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found.",
        )

    if product.version != body.version:
        logger.warning("Race condition encountered", extra=extra)
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Product has been modified by someone else. Please refresh and try again.",
        )

    update_fields = body.model_dump(
        exclude_unset=True, exclude={"version", "categories"}
    )
    for field, value in update_fields.items():
        setattr(product, field, value)

    if body.categories is not None:
        missing_cat_ids, categories = await verify_categories(body.categories, db)
        if missing_cat_ids:
            logger.info("Product update failed, due to missing categories", extra=extra)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid category ids: {list(missing_cat_ids)}",
            )

        product.categories = categories

    product.version += 1
    extra.update({"product_version": product.version})
    logger.debug("Incremented product version", extra=extra)

    await db.commit()
    await db.refresh(product)

    logger.info("Product updated successfully", extra=extra)

    return product


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_product(_: IsAdminDep, id: int, db: DBDep):
    extra = {"product_id", id}
    logger.info("Product deletion starts", extra=extra)

    result = await db.execute(select(Product).where(Product.id == id))
    logger.debug("Executed product lookup query", extra=extra)
    product = result.scalar_one_or_none()

    if not product:
        logger.warning("Product does not exist", extra=extra)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Product does not exist"
        )

    await db.delete(product)
    await db.commit()

    logger.info("Product deleted successfully", extra=extra)

    return
