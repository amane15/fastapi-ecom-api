from fastapi import HTTPException, status
from models.user import User
from dependencies import UserDep
from core.logger import logger


async def is_admin(user: UserDep) -> User:
    extra = {"user_id": user.id}
    logger.info("Admin check starts", extra=extra)

    if user.role != "admin":
        logger.warning("User is not an admin", extra=extra)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to access this endpoint",
        )

    logger.info("Admin check successfull", extra=extra)

    return user
