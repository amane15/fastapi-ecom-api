from enum import Enum
from datetime import datetime
from pydantic import BaseModel, EmailStr, ConfigDict


class UserRole(str, Enum):
    customer = "customer"
    admin = "admin"


class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str


class UserCreateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    name: str
    role: UserRole
    created_at: datetime
    updated_at: datetime


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserLoginResponse(BaseModel):
    refresh_token: str
    access_token: str


class RefreshTokenBody(BaseModel):
    refresh_token: str


class ListUserResponse(BaseModel):
    pass
