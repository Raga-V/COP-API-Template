"""
app/dependencies.py — Reusable FastAPI dependency functions.

Provides:
  - get_db              : yields an AsyncSession, rolls back on error
  - get_current_user    : validates a Bearer access token and returns the User
  - get_current_active_user  : additionally checks is_active flag
  - get_current_superuser    : additionally checks is_superuser flag
"""

from __future__ import annotations

from typing import Annotated, AsyncGenerator

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import ACCESS_TOKEN_TYPE, decode_token
from app.crud.user import get_user_by_id
from app.db.session import AsyncSessionLocal
from app.models.user import User

# Points to the login endpoint so Swagger UI can auto-fill the token
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


# ── Database session ───────────────────────────────────────────────────────────

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Provide a transactional database session; roll back on any exception."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise


# ── Auth dependencies ──────────────────────────────────────────────────────────

async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    """
    Validate the Bearer access token and return the corresponding User.

    Raises 401 for:
      - Missing / malformed / expired tokens
      - Wrong token type (e.g. refresh token used as access token)
      - Non-existent user
    """
    _401 = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    payload = decode_token(token)
    if not payload:
        raise _401

    if payload.get("type") != ACCESS_TOKEN_TYPE:
        raise _401

    user_id: str | None = payload.get("sub")
    if not user_id:
        raise _401

    user = await get_user_by_id(db, int(user_id))
    if not user:
        raise _401

    return user


async def get_current_active_user(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    """Extends get_current_user; additionally rejects disabled accounts."""
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled",
        )
    return current_user


async def get_current_superuser(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> User:
    """Extends get_current_active_user; additionally requires superuser flag."""
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient privileges",
        )
    return current_user
