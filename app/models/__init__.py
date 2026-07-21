"""
app/models/__init__.py

Re-export all ORM models so that a single
    import app.models
ensures every model class is registered in Base.metadata before
create_all() is called.
"""

from app.models.user import User  # noqa: F401

__all__ = ["User"]
