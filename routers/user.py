import jwt
import os
from fastapi import APIRouter, status, HTTPException, Request
from fastapi.responses import JSONResponse
from schemas.user import (
    UserCreateResponse,
    UserCreate,
    UserLogin,
    UserLoginResponse,
    RefreshTokenBody,
)
from models.user import User
from models.refresh_token import RefreshToken
from sqlalchemy import select, and_
from core.hash import hash_password, verify_password, hash_token, verify_token_hash
from core.token import (
    generate_refresh_token,
    generate_access_token,
    decode_refresh_token,
)
from authlib.integrations.starlette_client import OAuth
from fastapi.security import OAuth2PasswordBearer
from core.dependancies import DBDep
from core.logger import logger
from dependencies import UserDep

router = APIRouter(prefix="/users", tags=["Users"])
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/users/login")


@router.post(
    "/", response_model=UserCreateResponse, status_code=status.HTTP_201_CREATED
)
async def create_user(body: UserCreate, db: DBDep):
    logger.info("User registration starts", extra={"email": body.email})
    result = await db.execute(select(User).where(User.email == body.email))
    logger.debug("Executed user lookup query", extra={"email": body.email})
    user = result.scalar_one_or_none()

    if user:
        logger.warning(f"User already exists", extra={"email": body.email})
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="User already exist."
        )

    logger.info(f"User does not exist. Creating new user", extra={"email": body.email})
    hashed_password = hash_password(body.password)
    logger.debug("Password hashed")

    user = User(
        name=body.name,
        email=body.email,
        password_hash=hashed_password,
    )

    db.add(user)

    await db.commit()
    await db.refresh(user)

    logger.info(
        f"User created successfully",
        extra={"email": user.email, "user_id": user.id, "username": user.name},
    )

    return user


async def create_new_refresh_token(user_id, payload, db: DBDep):
    # TODO: Add try catch for database calls
    result = await db.execute(
        select(RefreshToken).where(RefreshToken.user_id == user_id)
    )
    refresh_token = result.scalar_one_or_none()
    new_refresh_token, expires_in = generate_refresh_token(payload)
    token_hash = hash_token(new_refresh_token)

    if refresh_token:
        refresh_token.token = token_hash
        refresh_token.expires_at = expires_in
    else:
        refresh_token = RefreshToken(
            user_id=user_id, token=token_hash, expires_at=expires_in
        )

    db.add(refresh_token)
    await db.commit()

    return new_refresh_token


async def delete_old_refresh_token(user_id, token, db):
    token_hash = hash_token(token)
    result = await db.execute(
        select(RefreshToken).where(
            and_(RefreshToken.user_id == user_id, RefreshToken.token == token_hash)
        )
    )
    refresh_token = result.scalar_one_or_none()

    if not refresh_token:
        return

    await db.delete(refresh_token)
    await db.commit()


@router.post("/login", response_model=UserLoginResponse, status_code=status.HTTP_200_OK)
async def login(body: UserLogin, db: DBDep):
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

    refresh_token = await create_new_refresh_token(user.id, payload, db)
    access_token = generate_access_token(payload)

    return {
        "refresh_token": refresh_token,
        "access_token": access_token,
    }


@router.get("/me", response_model=UserCreateResponse)
async def me(
    user: UserDep,
):
    return user


@router.post(
    "/refresh", response_model=UserLoginResponse, status_code=status.HTTP_200_OK
)
async def refresh(body: RefreshTokenBody, db: DBDep):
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

        await delete_old_refresh_token(user_id, body.refresh_token, db)

        payload = {"sub": str(user_id)}
        access_token = generate_access_token(payload)
        refresh_token = await create_new_refresh_token(user_id, payload, db)

        return {"access_token": access_token, "refresh_token": refresh_token}

    except (jwt.InvalidSignatureError, jwt.InvalidTokenError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid token"
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Token has expired."
        )


oauth = OAuth()
oauth.register(
    name="google",
    server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
    client_id=os.environ["GOOGLE_CLIENT_ID"],
    client_secret=os.environ["GOOGLE_CLIENT_SECRET"],
    client_kwargs={"scope": "openid email profile"},
)


@router.get("/login/google")
async def login_with_google(request: Request):
    logger.info("Google login begin", extra={"Test": "test"})
    redirect_uri = request.url_for("google_auth_callback")
    return await oauth.google.authorize_redirect(request, redirect_uri)


@router.get(
    "/auth/callback", response_model=UserLoginResponse, status_code=status.HTTP_200_OK
)
async def google_auth_callback(request: Request, db: DBDep):
    token = await oauth.google.authorize_access_token(request)
    user_info = token.get("userinfo")

    if not user_info:
        user_info = await oauth.google.parse_id_token(request, token)

    verified_email = user_info.get("email_verified", False)
    email = user_info.get("email", None)
    if not verified_email or not email:
        raise HTTPException(
            detail="Unable to authenticate with Google. Please try another login method.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    # After verification, check if user exist or not
    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    user_id = None
    # if not create it
    if not user:
        user = User(email=email, name=user_info.get("name", ""))
        db.add(user)
        await db.commit()
        await db.refresh(user)
        user_id = user.id
    else:
        user_id = user.id
        result = await db.execute(
            select(RefreshToken).where(RefreshToken.user_id == user.id)
        )
        old_refresh_token = result.scalar_one_or_none()
        if old_refresh_token:
            await db.delete(old_refresh_token)
            await db.commit()

    payload = {"sub": str(user_id)}
    access_token = generate_access_token(payload)
    refresh_token = await create_new_refresh_token(user.id, payload, db)

    # and send access token and refresh token
    return {"access_token": access_token, "refresh_token": refresh_token}


@router.post("/logout", status_code=status.HTTP_200_OK)
async def logout(user: UserDep, db: DBDep):
    result = await db.execute(
        select(RefreshToken).where(RefreshToken.user_id == user.id)
    )
    refresh_token = result.scalar_one_or_none()

    if refresh_token:
        await db.delete(refresh_token)
        await db.commit()

    return JSONResponse(
        content="Logged out successfully", status_code=status.HTTP_200_OK
    )


# @router.get("/login/google")
# async def login_with_google():
#     params = {
#         "client_id": os.environ["GOOGLE_CLIENT_ID"],
#         "response_type": "code",
#         "scope": "openid email profile",
#         "redirect_uri": os.environ["DEV_REDIRECT_URI"],
#         "state": "secret_for_csrf_protection",
#         "access_type": "offline",
#         "prompt": "consent",
#     }

#     url = httpx.URL(os.environ["GOOGLE_AUTH_URL"], params=params)
#     print("===============LOGIN WITH GOOGLE=================")
#     print(url)
#     print("=================================================")
#     return RedirectResponse(url)


# @router.get("/auth/callback")
# async def google_auth_callback(request: Request):
#     print("callback endpoint")
#     code = request.query_params.get("code")
#     if not code:
#         return JSONResponse(
#             {"error": "No code returned"}, status_code=status.HTTP_400_BAD_REQUEST
#         )

#     # Exchange code for tokens
#     token_req = {
#         "code": code,
#         "client_id": os.environ["GOOGLE_CLIENT_ID"],
#         "client_secret": os.environ["GOOGLE_CLIENT_SECRET"],
#         "redirect_uri": os.environ["DEV_REDIRECT_URI"],
#         "grant_type": "authorization_code",
#     }

#     async with httpx.AsyncClient() as client:
#         token_res = await client.post(os.environ["GOOGLE_TOKEN_URL"], data=token_req)
#     token_data = token_res.json()

#     print("==============TOKEN DATA===================")
#     print(token_data)
#     print("===========================================")

#     id_token = token_data.get("id_token")
#     access_token = token_data.get("access_token")

#     if not id_token:
#         return JSONResponse(
#             {"error": "No ID token received"}, status_code=status.HTTP_400_BAD_REQUEST
#         )

#     # verify id token using google's jwks
#     async with httpx.AsyncClient() as client:
#         jwks_res = await client.get(os.environ["GOOGLE_JWKS_URL"])
#     jwks = jwks_res.json()

#     try:
#         decoded = jwt.decode(id_token, options={"verify_signature": False})
#     except Exception as e:
#         return JSONResponse(
#             {"error": f"Invalid token: {str(e)}"},
#             status_code=status.HTTP_400_BAD_REQUEST,
#         )

#     print("================USER INFO=====================")
#     print(decoded)
#     print("==============================================")
#     return JSONResponse(content=decoded)
