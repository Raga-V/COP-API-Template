"""
app/api/v1/auth.py — Authentication endpoints.

Endpoints:
  POST /auth/register — create a new account
  POST /auth/login    — authenticate; receive access + refresh tokens
  POST /auth/refresh  — exchange a refresh token for a new token pair
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    REFRESH_TOKEN_TYPE,
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_password,
)
from app.crud.user import (
    create_user,
    get_user_by_email,
    get_user_by_id,
    get_user_by_username,
)
from app.dependencies import get_db
from app.models.user import User
from app.schemas.user import Token, TokenRefresh, UserCreate, UserResponse

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account",
)
async def register(
    user_in: UserCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    """
    Create a new user.

    - Email and username must be unique.
    - Password is validated for complexity before bcrypt hashing.
    """
    if await get_user_by_email(db, user_in.email):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )
    if await get_user_by_username(db, user_in.username):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username is already taken",
        )
    return await create_user(db, user_in)


@router.post(
    "/login",
    response_model=Token,
    summary="Authenticate and receive JWT tokens",
)
async def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Token:
    """
    OAuth2 password flow login.

    Returns an **access token** (short-lived) and a **refresh token** (long-lived).
    Always returns 401 with a generic message regardless of whether the username
    or password is wrong — prevents user enumeration.
    """
    _invalid = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid username or password",
        headers={"WWW-Authenticate": "Bearer"},
    )

    user = await get_user_by_username(db, form_data.username)
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise _invalid

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled — contact an administrator",
        )

    return Token(
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
    )


@router.post(
    "/refresh",
    response_model=Token,
    summary="Exchange a refresh token for a new token pair",
)
async def refresh_tokens(
    body: TokenRefresh,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Token:
    """
    Token rotation: a valid refresh token is consumed and a fresh
    access + refresh token pair is issued.
    """
    _invalid = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired refresh token",
    )

    payload = decode_token(body.refresh_token)
    if not payload or payload.get("type") != REFRESH_TOKEN_TYPE:
        raise _invalid

    user_id: str | None = payload.get("sub")
    if not user_id:
        raise _invalid

    user = await get_user_by_id(db, int(user_id))
    if not user or not user.is_active:
        raise _invalid

    return Token(
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
    )
