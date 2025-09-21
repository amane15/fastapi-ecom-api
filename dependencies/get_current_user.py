import jwt
from fastapi import Request, HTTPException, status, Depends
from core.token import decode_access_token
from core.dependancies import DBDep
from typing import Annotated
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from db.session import get_db
from models.user import User
from core.logger import logger


async def get_current_user(request: Request, db: DBDep) -> User:
    extra = {}
    logger.info("Current user fetching starts", extra=extra)

    auth_header = request.headers.get("Authorization", None)

    if not auth_header or not auth_header.startswith("Bearer "):
        logger.warning("Missing of malformed auth header", extra=extra)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )

    parts = auth_header.split(" ")
    if len(parts) != 2 or parts[0] != "Bearer":
        logger.debug("Malformd authorization header", extra=extra)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials"
        )

    try:
        payload = decode_access_token(parts[1])
        user_id = int(payload.get("sub"))
        extra.update({"user_id": user_id})
        logger.debug("Decoded access token", extra=extra)

        result = await db.execute(select(User).where(User.id == user_id))
        logger.debug("Executed user lookup query", extra=extra)
        user = result.scalar_one_or_none()

        if not user:
            logger.warning("User does not exist", extra=extra)
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials"
            )

        logger.info("Fetched user successfully", extra=extra)
        return user

    except jwt.ExpiredSignatureError:
        logger.error("Expired token", extra=extra)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials"
        )
    except (jwt.InvalidSignatureError, jwt.InvalidTokenError, ValueError) as e:
        logger.error("Malformed token", extra=extra)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials"
        )


UserDep = Annotated[User, Depends(get_current_user)]
IsLoggedInDep = UserDep
