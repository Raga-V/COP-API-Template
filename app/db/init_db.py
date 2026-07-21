"""
app/db/init_db.py — Database initialisation utilities.

Called during application startup via the lifespan context manager.
Uses SQLAlchemy's metadata to create all tables defined in the ORM models.

NOTE: For production schema changes, use a migration tool (e.g., Alembic).
      create_all() is idempotent and safe to call on every startup because
      it skips tables that already exist.
"""

from __future__ import annotations

import logging

# Import models here so that Base.metadata is populated before create_all()
import app.models  # noqa: F401 — side-effect import

from app.db.base import Base
from app.db.session import engine

logger = logging.getLogger(__name__)


async def create_tables() -> None:
    """Create all ORM-mapped tables that do not yet exist."""
    async with engine.begin() as conn:
        logger.info("Initialising database schema…")
        await conn.run_sync(Base.metadata.create_all)
        logger.info("Database schema is ready.")
