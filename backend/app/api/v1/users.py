"""User management API endpoints."""
from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_active_user, get_current_user_with_role
from app.core.database import get_db
from app.models.user import User as UserModel
from app.schemas.user import User, UserUpdate
from app.services.user import UserService


router = APIRouter()


@router.get("/me", response_model=User)
async def get_current_user(
    current_user: UserModel = Depends(get_current_active_user)
):
    """
    Get current user information.

    Args:
        current_user: Current authenticated user

    Returns:
        Current user data
    """
    return current_user


@router.put("/me", response_model=User)
async def update_current_user(
    user_update: UserUpdate,
    current_user: UserModel = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Update current user information.

    Args:
        user_update: Update data
        current_user: Current authenticated user
        db: Database session

    Returns:
        Updated user data
    """
    # Prevent users from changing their own role
    if user_update.role is not None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot change your own role"
        )

    user_service = UserService(db)
    updated_user = await user_service.update_user(current_user.id, user_update)
    return updated_user


@router.get("/", response_model=List[User])
async def list_users(
    skip: int = 0,
    limit: int = 100,
    current_user: UserModel = Depends(get_current_user_with_role("admin")),
    db: AsyncSession = Depends(get_db)
):
    """
    List all users (admin only).

    Args:
        skip: Number of records to skip
        limit: Maximum number of records
        current_user: Current authenticated user (must be admin)
        db: Database session

    Returns:
        List of users
    """
    user_service = UserService(db)
    users = await user_service.get_users(skip=skip, limit=limit)
    return users


@router.get("/{user_id}", response_model=User)
async def get_user(
    user_id: UUID,
    current_user: UserModel = Depends(get_current_user_with_role("admin")),
    db: AsyncSession = Depends(get_db)
):
    """
    Get user by ID (admin only).

    Args:
        user_id: User ID
        current_user: Current authenticated user (must be admin)
        db: Database session

    Returns:
        User data

    Raises:
        HTTPException: If user not found
    """
    user_service = UserService(db)
    user = await user_service.get_user(user_id)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    return user


@router.put("/{user_id}", response_model=User)
async def update_user(
    user_id: UUID,
    user_update: UserUpdate,
    current_user: UserModel = Depends(get_current_user_with_role("admin")),
    db: AsyncSession = Depends(get_db)
):
    """
    Update user by ID (admin only).

    Args:
        user_id: User ID
        user_update: Update data
        current_user: Current authenticated user (must be admin)
        db: Database session

    Returns:
        Updated user data

    Raises:
        HTTPException: If user not found
    """
    user_service = UserService(db)
    updated_user = await user_service.update_user(user_id, user_update)
    return updated_user


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: UUID,
    current_user: UserModel = Depends(get_current_user_with_role("owner")),
    db: AsyncSession = Depends(get_db)
):
    """
    Delete user by ID (owner only).

    Args:
        user_id: User ID
        current_user: Current authenticated user (must be owner)
        db: Database session

    Raises:
        HTTPException: If user not found or trying to delete self
    """
    if user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot delete your own account"
        )

    user_service = UserService(db)
    await user_service.delete_user(user_id)
