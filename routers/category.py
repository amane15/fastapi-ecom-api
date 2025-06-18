from models.category import Category
from sqlalchemy import select
from fastapi import APIRouter
from core.dependancies import DBDep

router = APIRouter(prefix="/categories", tags=["Category"])


@router.get("/")
async def get_categories(db: DBDep, limit: int = 10, offset: int = 0):
    pass


@router.get("/{id}")
async def get_category(id: int, db: DBDep):
    pass


@router.post("/")
async def create_category(body: str, db: DBDep):
    pass


@router.patch("/{id}")
async def update_category(id: int, body: str, db: DBDep):
    pass


@router.delete("/{id}")
async def delete_category(id: int, db: DBDep):
    pass
