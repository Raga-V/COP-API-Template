"""
tests/test_health.py — Smoke tests for the health endpoint and auth flow.
"""

from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health_check(client: AsyncClient) -> None:
    """GET /health should return 200 with status=healthy."""
    response = await client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "version" in data


@pytest.mark.asyncio
async def test_register_user(client: AsyncClient) -> None:
    """POST /api/v1/auth/register should create a user and return 201."""
    payload = {
        "email": "test@example.com",
        "username": "testuser",
        "password": "SecurePass1!",
        "full_name": "Test User",
    }
    response = await client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == payload["email"]
    assert data["username"] == payload["username"]
    assert "hashed_password" not in data


@pytest.mark.asyncio
async def test_register_duplicate_email(client: AsyncClient) -> None:
    """Registering with an existing email should return 409."""
    payload = {
        "email": "dup@example.com",
        "username": "user1",
        "password": "SecurePass1!",
    }
    await client.post("/api/v1/auth/register", json=payload)

    payload["username"] = "user2"
    response = await client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 409


@pytest.mark.asyncio
async def test_login_and_get_token(client: AsyncClient) -> None:
    """Successful login should return access_token and refresh_token."""
    # Register first
    await client.post(
        "/api/v1/auth/register",
        json={"email": "login@example.com", "username": "loginuser", "password": "SecurePass1!"},
    )
    # Login
    response = await client.post(
        "/api/v1/auth/login",
        data={"username": "loginuser", "password": "SecurePass1!"},
    )
    assert response.status_code == 200
    token = response.json()
    assert "access_token" in token
    assert "refresh_token" in token
    assert token["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_login_wrong_password(client: AsyncClient) -> None:
    """Wrong credentials should return 401, not reveal which field is wrong."""
    response = await client.post(
        "/api/v1/auth/login",
        data={"username": "nobody", "password": "WrongPass1!"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_get_me_requires_auth(client: AsyncClient) -> None:
    """GET /users/me without a token should return 401."""
    response = await client.get("/api/v1/users/me")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_get_me_authenticated(client: AsyncClient) -> None:
    """Authenticated GET /users/me should return the user's own profile."""
    # Register + login
    await client.post(
        "/api/v1/auth/register",
        json={"email": "me@example.com", "username": "meuser", "password": "SecurePass1!"},
    )
    login_resp = await client.post(
        "/api/v1/auth/login",
        data={"username": "meuser", "password": "SecurePass1!"},
    )
    access_token = login_resp.json()["access_token"]

    me_resp = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert me_resp.status_code == 200
    assert me_resp.json()["username"] == "meuser"


@pytest.mark.asyncio
async def test_refresh_token(client: AsyncClient) -> None:
    """A valid refresh token should return a new token pair."""
    await client.post(
        "/api/v1/auth/register",
        json={"email": "refresh@example.com", "username": "refreshuser", "password": "SecurePass1!"},
    )
    login_resp = await client.post(
        "/api/v1/auth/login",
        data={"username": "refreshuser", "password": "SecurePass1!"},
    )
    refresh_token = login_resp.json()["refresh_token"]

    refresh_resp = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert refresh_resp.status_code == 200
    new_tokens = refresh_resp.json()
    assert "access_token" in new_tokens
    assert "refresh_token" in new_tokens
