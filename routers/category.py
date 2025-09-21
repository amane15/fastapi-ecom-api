from sqlalchemy import select, func
from fastapi import APIRouter, status, HTTPException
from core.dependancies import DBDep
from models.category import Category
from schemas.category import (
    CategoryListResponse,
    CreateCategoryBody,
    UpdateCategoryBody,
    CategoryResponse,
)
from core.logger import logger
from dependencies import IsAdminDep

router = APIRouter(prefix="/categories", tags=["Category"])


@router.get("/", response_model=CategoryListResponse, status_code=status.HTTP_200_OK)
async def get_categories(db: DBDep, limit: int = 10, offset: int = 0):
    extra = {"limit": limit, "offset": offset}
    logger.info("Fetch categories starts", extra=extra)

    total = await db.scalar(select(func.count()).select_from(Category))
    extra.update({"total_categories": total})
    logger.debug("Executed categories count query", extra=extra)

    result = await db.execute(select(Category).limit(limit).offset(offset))
    logger.debug("Executed categories lookup query", extra=extra)
    categories = result.scalars().all()

    logger.info("Fetched categories successfully", extra=extra)

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "has_previous": offset > 0,
        "has_next": limit + offset < total,
        "categories": categories,
    }


@router.get("/{id}", response_model=CategoryResponse, status_code=status.HTTP_200_OK)
async def get_category(id: int, db: DBDep):
    extra = {"category_id", id}
    logger.info("Fetching category by id starts", extra=extra)

    result = await db.execute(select(Category).where(Category.id == id))
    logger.debug("Executed category lookup query", extra=extra)
    category = result.scalar_one_or_none()

    if not category:
        logger.warning("Category does not exist", extra=extra)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Category does not exist."
        )

    logger.info("Fetched category succesfully", extra=extra)
    return category


@router.post("/", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
async def create_category(_: IsAdminDep, body: CreateCategoryBody, db: DBDep):
    extra = {"category_name": body.name}
    logger.info("Category creation starts", extra=extra)

    category = Category(name=body.name)

    db.add(category)
    await db.commit()
    await db.refresh(category)

    extra.update({"category_id": category.id})

    logger.info("Category created successfully", extra=extra)

    return category


@router.patch("/{id}", response_model=CategoryResponse, status_code=status.HTTP_200_OK)
async def update_category(_: IsAdminDep, id: int, body: UpdateCategoryBody, db: DBDep):
    extra = {"category_id": id, "category_name": body.name}
    logger.info("Category update starts", extra=extra)

    result = await db.execute(select(Category).where(Category.id == id))
    logger.debug("Executed category lookup query", extra=extra)
    category = result.scalar_one_or_none()

    if not category:
        logger.warning("Category does not exist", extra=extra)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Category does not exist."
        )

    if body.version != category.version:
        logger.warning("Race condition encountered", extra=extra)
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Category has been modified by someone else. Please refresh and try again.",
        )

    category.name = body.name
    category.version += 1
    logger.debug("category version updated", category.version)

    await db.commit()
    await db.refresh(category)

    extra.update({"category_name": category.name})
    logger.info("Category updated successfully", extra=extra)

    return category


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_category(_: IsAdminDep, id: int, db: DBDep):
    extra = {"category_id": id}
    logger.info("Category deletion starts", extra=extra)

    result = await db.execute(select(Category).where(Category.id == id))
    logger.debug("Executed category lookup query", extra=extra)
    category = result.scalar_one_or_none()

    if not category:
        logger.warning("Category does not exist", extra=extra)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Category does not exist."
        )

    await db.delete(category)
    await db.commit()

    logger.info("Category deleted successfully", extra=extra)

    return
