"""
app/db/session.py — Async SQLAlchemy engine and session factory.

Connection hardening:
  - pool_pre_ping     : drop stale connections before reuse
  - pool_recycle      : recycle connections after 1 hour (avoids MySQL 8-hour wait_timeout)
  - DB_SSL_REQUIRED   : enforce TLS between app and MySQL server
"""

from __future__ import annotations

import ssl

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config import settings

# ── SSL context ───────────────────────────────────────────────────────────────

_ssl_ctx: ssl.SSLContext | None = None
if settings.DB_SSL_REQUIRED:
    _ssl_ctx = ssl.create_default_context()
    _ssl_ctx.check_hostname = True
    _ssl_ctx.verify_mode = ssl.CERT_REQUIRED

_connect_args: dict = {}
if _ssl_ctx is not None:
    _connect_args["ssl"] = _ssl_ctx

# ── Engine ────────────────────────────────────────────────────────────────────

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,       # log SQL only in debug mode
    pool_pre_ping=True,        # validate connection health before use
    pool_size=10,              # base pool size
    max_overflow=20,           # extra connections allowed under load
    pool_recycle=3600,         # seconds before recycling a connection
    connect_args=_connect_args,
)

# ── Session factory ───────────────────────────────────────────────────────────

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,    # avoid lazy-load errors after commit
    autoflush=False,
    autocommit=False,
)
