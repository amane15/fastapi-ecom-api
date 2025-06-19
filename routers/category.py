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

router = APIRouter(prefix="/categories", tags=["Category"])


@router.get("/", response_model=CategoryListResponse, status_code=status.HTTP_200_OK)
async def get_categories(db: DBDep, limit: int = 10, offset: int = 0):
    total = await db.scalar(select(func.count()).select_from(Category))
    result = await db.execute(select(Category).limit(limit).offset(offset))
    categories = result.scalars().all()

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
    result = await db.execute(select(Category).where(Category.id == id))
    category = result.scalar_one_or_none()

    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Category does not exist."
        )

    return category


@router.post("/", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
async def create_category(body: CreateCategoryBody, db: DBDep):
    category = Category(name=body.name)

    db.add(category)
    await db.commit()
    await db.refresh(category)

    return category


@router.patch("/{id}", response_model=CategoryResponse, status_code=status.HTTP_200_OK)
async def update_category(id: int, body: UpdateCategoryBody, db: DBDep):
    result = await db.execute(select(Category).where(Category.id == id))
    category = result.scalar_one_or_none()

    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Category does not exist."
        )

    if body.version != category.version:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Category has been modified by someone else. Please refresh and try again.",
        )

    category.name = body.name
    category.version += 1

    await db.commit()
    await db.refresh(category)

    return category


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_category(id: int, db: DBDep):
    result = await db.execute(select(Category).where(Category.id == id))
    category = result.scalar_one_or_none()

    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Category does not exist."
        )

    await db.delete(category)
    await db.commit()

    return
