"""
tests/conftest.py — Shared pytest fixtures.

Uses an in-memory SQLite database (via aiosqlite) for tests so that no
live MySQL instance is required.  The real MySQL engine is replaced via
FastAPI's dependency_overrides mechanism.
"""

from __future__ import annotations

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.db.base import Base
from app.dependencies import get_db
from app.main import app

# In-memory SQLite for isolated, fast tests
_TEST_DB_URL = "sqlite+aiosqlite:///:memory:"


@pytest_asyncio.fixture(scope="function")
async def test_db() -> AsyncSession:
    """
    Provide an async SQLite session with a fresh schema per test function.
    Tables are created before the test and dropped after.
    """
    engine = create_async_engine(_TEST_DB_URL, echo=False)
    session_factory = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with session_factory() as session:
        yield session

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def client(test_db: AsyncSession) -> AsyncClient:
    """
    Return an HTTPX AsyncClient wired to the test FastAPI app.
    The real DB dependency is overridden with the test SQLite session.
    """

    async def _override_get_db():
        yield test_db

    app.dependency_overrides[get_db] = _override_get_db

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="https://testserver",
    ) as ac:
        yield ac

    app.dependency_overrides.clear()
