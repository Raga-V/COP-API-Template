"""
app/crud/user.py — User CRUD helpers.

Security notes:
  - All queries go through the SQLAlchemy ORM (parameterised).
  - No raw SQL strings — SQL injection is structurally impossible.
  - Password hashing is handled here so callers never deal with plaintext.
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_password_hash
from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate


# ── Read ───────────────────────────────────────────────────────────────────────

async def get_user_by_id(db: AsyncSession, user_id: int) -> Optional[User]:
    result = await db.execute(select(User).where(User.id == user_id))
    return result.scalar_one_or_none()


async def get_user_by_email(db: AsyncSession, email: str) -> Optional[User]:
    result = await db.execute(select(User).where(User.email == email))
    return result.scalar_one_or_none()


async def get_user_by_username(db: AsyncSession, username: str) -> Optional[User]:
    result = await db.execute(select(User).where(User.username == username))
    return result.scalar_one_or_none()


# ── Create ─────────────────────────────────────────────────────────────────────

async def create_user(db: AsyncSession, user_in: UserCreate) -> User:
    """
    Create a new user.  The plaintext password from the schema is hashed
    immediately and never persisted or logged.
    """
    db_user = User(
        email=user_in.email,
        username=user_in.username,
        full_name=user_in.full_name,
        hashed_password=get_password_hash(user_in.password),
    )
    db.add(db_user)
    await db.commit()
    await db.refresh(db_user)
    return db_user


# ── Update ─────────────────────────────────────────────────────────────────────

async def update_user(db: AsyncSession, user: User, user_in: UserUpdate) -> User:
    """Apply partial updates (only fields explicitly provided in the request)."""
    update_data = user_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(user, field, value)
    await db.commit()
    await db.refresh(user)
    return user


# ── Delete ─────────────────────────────────────────────────────────────────────

async def delete_user(db: AsyncSession, user: User) -> None:
    await db.delete(user)
    await db.commit()
