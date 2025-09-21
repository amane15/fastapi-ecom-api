import jwt
from typing import Any, TypedDict
from datetime import datetime, timedelta, timezone

ALGORITHM = "HS256"
SECRET_KEY = "KEY"

ACCESS_TOKEN_EXPIRE_TIME_MINUTES = 15
REFRESH_TOKEN_EXPIRE_TIME_DAYS = 7


class TokensDict(TypedDict):
    access_token: str
    refresh_token: str


def generate_refresh_token(payload: dict[str, Any]) -> tuple[str, datetime]:
    expire_in = datetime.now(timezone.utc) + timedelta(
        days=REFRESH_TOKEN_EXPIRE_TIME_DAYS
    )
    claims = payload.copy()
    claims["exp"] = expire_in

    return jwt.encode(claims, SECRET_KEY, ALGORITHM), expire_in


def decode_refresh_token(token: str) -> dict:
    return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])


def generate_access_token(payload: dict[str, Any]) -> str:
    expire_in = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_TIME_MINUTES
    )
    claims = payload.copy()
    claims["exp"] = expire_in

    return jwt.encode(claims, SECRET_KEY, ALGORITHM)


def decode_access_token(token: str) -> dict[str, Any]:
    return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
