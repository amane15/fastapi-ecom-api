from fastapi import Depends, HTTPException, status
from typing import Annotated
from models.user import User
from .get_current_user import get_current_user


async def is_admin(user: Annotated[User, Depends(get_current_user)]) -> User:
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to access this endpoint",
        )

    return user
