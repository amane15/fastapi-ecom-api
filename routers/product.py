from fastapi import APIRouter, status, HTTPException
from schemas.product import (
    ProductResponse,
    CreateProductBody,
    UpdateProductBody,
    ProductListResponse,
)
from core.dependancies import DBDep
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from models.product import Product
from models.category import Category

router = APIRouter(prefix="/products", tags=["Products"])


async def verify_categories(
    category_ids: list[int], db: DBDep
) -> tuple[list[int], list[Category]]:
    result = await db.execute(select(Category).where(Category.id.in_(category_ids)))
    categories = result.scalars().all()

    found_cat_ids = {cat.id for cat in categories}
    ids = set(category_ids)
    missing_cat_ids = ids - found_cat_ids

    return missing_cat_ids, categories


@router.get("/", response_model=ProductListResponse, status_code=status.HTTP_200_OK)
async def products(db: DBDep, limit: int = 10, offset: int = 0):
    total = await db.scalar(select(func.count()).select_from(Product))
    result = await db.execute(
        select(Product).order_by(Product.id).limit(limit).offset(offset)
    )
    products = result.scalars().all()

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
    result = await db.execute(select(Product).where(Product.id == id))
    product = result.scalar_one_or_none()

    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with id {id} does not exist.",
        )

    return product


@router.post("/", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
async def create_product(body: CreateProductBody, db: DBDep):
    missing_cat_ids, categories = await verify_categories(body.categories, db)

    if missing_cat_ids:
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

    return product


@router.patch("/{id}", response_model=ProductResponse, status_code=status.HTTP_200_OK)
async def update_product(id: int, body: UpdateProductBody, db: DBDep):
    result = await db.execute(select(Product).where(Product.id == id))
    product = result.scalar_one_or_none()

    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found.",
        )

    if product.version != body.version:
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
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid category ids: {list(missing_cat_ids)}",
            )

        product.categories = categories

    product.version += 1

    await db.commit()
    await db.refresh(product)

    return product


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_product(id: int, db: DBDep):
    result = await db.execute(select(Product).where(Product.id == id))
    product = result.scalar_one_or_none()

    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Product does not exist"
        )

    await db.delete(product)
    await db.commit()

    return
