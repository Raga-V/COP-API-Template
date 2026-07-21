"""
app/schemas/user.py — Pydantic v2 request/response schemas.

Security notes:
  - Strict field constraints (min/max length, regex) on every input.
  - Password strength validator enforces complexity before hashing.
  - Response schemas never include hashed_password or internal flags
    that should not be exposed to clients.
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field, field_validator


# ── Request Schemas ───────────────────────────────────────────────────────────

class UserCreate(BaseModel):
    """Payload for POST /auth/register."""

    email: EmailStr
    username: str = Field(
        ...,
        min_length=3,
        max_length=50,
        pattern=r"^[a-zA-Z0-9_-]+$",
        description="3–50 chars; letters, digits, underscores, hyphens only",
    )
    full_name: Optional[str] = Field(None, max_length=100)
    password: str = Field(..., min_length=8, max_length=128)

    @field_validator("password")
    @classmethod
    def password_complexity(cls, v: str) -> str:
        errors = []
        if not re.search(r"[A-Z]", v):
            errors.append("at least one uppercase letter")
        if not re.search(r"[a-z]", v):
            errors.append("at least one lowercase letter")
        if not re.search(r"\d", v):
            errors.append("at least one digit")
        if not re.search(r'[!@#$%^&*()\-_=+\[\]{}|;:\'",.<>?/`~\\]', v):
            errors.append("at least one special character")
        if errors:
            raise ValueError("Password must contain " + ", ".join(errors))
        return v


class UserUpdate(BaseModel):
    """Payload for PATCH /users/me — only mutable fields."""

    full_name: Optional[str] = Field(None, max_length=100)


class LoginRequest(BaseModel):
    """Body for POST /auth/login (when not using form-data)."""

    username: str = Field(..., min_length=1, max_length=50)
    password: str = Field(..., min_length=1, max_length=128)


class TokenRefresh(BaseModel):
    """Payload for POST /auth/refresh."""

    refresh_token: str


# ── Response Schemas ──────────────────────────────────────────────────────────

class UserResponse(BaseModel):
    """Public user representation — hashed_password is never included."""

    id: int
    email: EmailStr
    username: str
    full_name: Optional[str]
    is_active: bool
    is_superuser: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class Token(BaseModel):
    """JWT token pair returned after successful authentication."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
