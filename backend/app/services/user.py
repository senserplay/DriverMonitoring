"""User service."""
from typing import List, Optional
from uuid import UUID
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.security import get_password_hash
from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.user import UserCreate, UserUpdate


class UserService:
    """Service for user operations."""

    def __init__(self, db: AsyncSession):
        """
        Initialize user service.

        Args:
            db: Database session
        """
        self.db = db
        self.user_repo = UserRepository(db)

    async def get_user(self, user_id: UUID) -> Optional[User]:
        """
        Get user by ID.

        Args:
            user_id: User ID

        Returns:
            User if found, None otherwise
        """
        return await self.user_repo.get_by_id(user_id)

    async def get_users(self, skip: int = 0, limit: int = 100) -> List[User]:
        """
        Get list of users.

        Args:
            skip: Number of records to skip
            limit: Maximum number of records

        Returns:
            List of users
        """
        return await self.user_repo.get_multi(skip=skip, limit=limit)

    async def update_user(self, user_id: UUID, user_update: UserUpdate) -> User:
        """
        Update user.

        Args:
            user_id: User ID
            user_update: Update data

        Returns:
            Updated user

        Raises:
            HTTPException: If user not found
        """
        user = await self.user_repo.get_by_id(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )

        # Hash password if provided
        update_data = user_update.model_dump(exclude_unset=True)
        if "password" in update_data:
            update_data["hashed_password"] = get_password_hash(update_data.pop("password"))

        return await self.user_repo.update(user, update_data)

    async def delete_user(self, user_id: UUID) -> User:
        """
        Delete user.

        Args:
            user_id: User ID

        Returns:
            Deleted user

        Raises:
            HTTPException: If user not found
        """
        user = await self.user_repo.delete(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        return user
