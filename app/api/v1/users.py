"""
app/api/v1/users.py — User management endpoints.

Access control:
  GET  /users/me         — any authenticated active user
  PATCH /users/me        — any authenticated active user (own profile only)
  GET  /users/{id}       — superuser only
  DELETE /users/{id}     — superuser only; cannot self-delete
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.crud.user import delete_user, get_user_by_id, update_user
from app.dependencies import (
    get_current_active_user,
    get_current_superuser,
    get_db,
)
from app.models.user import User
from app.schemas.user import UserResponse, UserUpdate

router = APIRouter(prefix="/users", tags=["Users"])


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current user profile",
)
async def get_me(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> User:
    """Return the authenticated user's own profile."""
    return current_user


@router.patch(
    "/me",
    response_model=UserResponse,
    summary="Update current user profile",
)
async def update_me(
    user_in: UserUpdate,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    """Update the authenticated user's own mutable fields."""
    return await update_user(db, current_user, user_in)


@router.get(
    "/{user_id}",
    response_model=UserResponse,
    summary="Get a user by ID (superuser only)",
)
async def get_user(
    user_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_superuser)],
) -> User:
    """Retrieve any user's profile. Requires superuser privileges."""
    user = await get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user


@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a user (superuser only)",
)
async def remove_user(
    user_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_superuser)],
) -> None:
    """
    Permanently delete a user account.

    Requires superuser privileges.
    Superusers cannot delete their own account.
    """
    user = await get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if user.id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot delete your own account",
        )
    await delete_user(db, user)
