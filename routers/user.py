import jwt


from db.session import get_db
from typing import Annotated
from fastapi import APIRouter, status, Depends, HTTPException
from schemas.user import (
    UserCreateResponse,
    UserCreate,
    UserLogin,
    UserLoginResponse,
    RefreshTokenBody,
    RefreshTokenResponse,
)
from models.user import User
from models.refresh_token import RefreshToken
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from core.hash import hash_password, verify_password, hash_token, verify_token_hash
from core.token import (
    generate_refresh_token,
    generate_access_token,
    decode_refresh_token,
)
from dependencies.get_current_user import get_current_user

router = APIRouter(prefix="/users", tags=["Users"])


@router.post(
    "/", response_model=UserCreateResponse, status_code=status.HTTP_201_CREATED
)
async def create_user(body: UserCreate, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(User).where(User.email == body.email))
    user = result.scalar_one_or_none()

    if user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="User already exist."
        )

    hashed_password = hash_password(body.password)

    user = User(
        name=body.name,
        email=body.email,
        password_hash=hashed_password,
    )

    db.add(user)

    await db.commit()
    await db.refresh(user)

    return user


@router.post("/login", response_model=UserLoginResponse, status_code=status.HTTP_200_OK)
async def login(body: UserLogin, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(User).where(User.email == body.email))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="User does not exist"
        )

    match = verify_password(body.password, user.password_hash)

    if not match:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid email or password",
        )

    payload = {"sub": str(user.id)}

    refresh_token, expires_in = generate_refresh_token(payload)
    token_hash = hash_token(refresh_token)

    token = RefreshToken(
        user_id=user.id, token=token_hash, user=user, expires_at=expires_in
    )

    db.add(token)
    await db.commit()

    return {
        "refresh_token": refresh_token,
        "access_token": generate_access_token(payload),
    }


@router.get("/me", response_model=UserCreateResponse)
async def me(
    user: Annotated[User, Depends(get_current_user)],
):
    return user


@router.post(
    "/refresh", response_model=RefreshTokenResponse, status_code=status.HTTP_200_OK
)
async def refresh(body: RefreshTokenBody, db: Annotated[AsyncSession, Depends(get_db)]):
    try:
        token = decode_refresh_token(body.refresh_token)
        user_id = token.get("sub", None)

        user_id = int(user_id)
        result = await db.execute(
            select(RefreshToken).where(RefreshToken.user_id == user_id)
        )
        refresh_token = result.scalar_one_or_none()

        if not refresh_token:
            raise jwt.InvalidTokenError

        if not verify_token_hash(refresh_token.token, body.refresh_token):
            raise jwt.InvalidTokenError

        access_token = generate_access_token({"sub": str(user_id)})

        return {"access_token": access_token}

    except (jwt.InvalidSignatureError, jwt.InvalidTokenError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid token"
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Token has expired."
        )
