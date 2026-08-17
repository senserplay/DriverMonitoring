"""Tests for user endpoints."""
import pytest
from httpx import AsyncClient
from app.core.config import settings


class TestUsers:
    """Test user endpoints."""

    @pytest.mark.asyncio
    async def test_get_current_user(self, client: AsyncClient, test_user, user_token_headers):
        """Test getting current user."""
        response = await client.get(
            f"{settings.API_V1_STR}/users/me",
            headers=user_token_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == test_user.email
        assert data["id"] == str(test_user.id)

    @pytest.mark.asyncio
    async def test_get_current_user_unauthorized(self, client: AsyncClient):
        """Test getting current user without authentication."""
        response = await client.get(f"{settings.API_V1_STR}/users/me")
        assert response.status_code == 403  # No credentials provided

    @pytest.mark.asyncio
    async def test_update_current_user(self, client: AsyncClient, test_user, user_token_headers):
        """Test updating current user."""
        response = await client.put(
            f"{settings.API_V1_STR}/users/me",
            headers=user_token_headers,
            json={"full_name": "Updated Name"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["full_name"] == "Updated Name"

    @pytest.mark.asyncio
    async def test_update_current_user_role_forbidden(
        self, client: AsyncClient, test_user, user_token_headers
    ):
        """Test that users cannot change their own role."""
        response = await client.put(
            f"{settings.API_V1_STR}/users/me",
            headers=user_token_headers,
            json={"role": "admin"}
        )
        assert response.status_code == 403
        assert "Cannot change your own role" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_list_users_as_admin(
        self, client: AsyncClient, test_user, test_admin, admin_token_headers
    ):
        """Test listing users as admin."""
        response = await client.get(
            f"{settings.API_V1_STR}/users/",
            headers=admin_token_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 2  # At least test_user and test_admin

    @pytest.mark.asyncio
    async def test_list_users_as_regular_user_forbidden(
        self, client: AsyncClient, test_user, user_token_headers
    ):
        """Test that regular users cannot list all users."""
        response = await client.get(
            f"{settings.API_V1_STR}/users/",
            headers=user_token_headers
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_get_user_by_id_as_admin(
        self, client: AsyncClient, test_user, admin_token_headers
    ):
        """Test getting user by ID as admin."""
        response = await client.get(
            f"{settings.API_V1_STR}/users/{test_user.id}",
            headers=admin_token_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == str(test_user.id)
        assert data["email"] == test_user.email

    @pytest.mark.asyncio
    async def test_update_user_as_admin(
        self, client: AsyncClient, test_user, admin_token_headers
    ):
        """Test updating user as admin."""
        response = await client.put(
            f"{settings.API_V1_STR}/users/{test_user.id}",
            headers=admin_token_headers,
            json={"role": "manager"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["role"] == "manager"
