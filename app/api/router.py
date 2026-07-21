"""
app/api/router.py — Central router that aggregates all versioned sub-routers.

Adding a new API version:
  1. Create app/api/v2/ with its own __init__.py and endpoint modules.
  2. Import the v2 router here and include it with prefix "/v2".
"""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1 import auth, users

api_router = APIRouter()

api_router.include_router(auth.router)
api_router.include_router(users.router)
