"""Authentication dependencies for FastAPI."""

from typing import Optional
from uuid import UUID
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from .database import get_session
from infrastructure.auth.token_service_impl import TokenServiceImpl
from infrastructure.repositories.user_repository_impl import UserRepositoryImpl
from domain.entities.user import User
from domain.exceptions.auth import AuthenticationError

# Security scheme
security = HTTPBearer()
token_service = TokenServiceImpl()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    session: AsyncSession = Depends(get_session)
) -> User:
    """Get current authenticated user."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        # Decode token
        payload = token_service.decode_token(credentials.credentials)
        user_id_str = payload.get("sub")
        if user_id_str is None:
            raise credentials_exception
        
        user_id = UUID(user_id_str)
    except (ValueError, TypeError):
        raise credentials_exception
    
    # Get user from database
    user_repository = UserRepositoryImpl(session)
    user = await user_repository.get_by_id(user_id)
    
    if user is None:
        raise credentials_exception
    
    return user


async def get_current_active_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """Get current active user."""
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive user"
        )
    return current_user


def get_tenant_id_from_token(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> UUID:
    """Extract tenant ID from token."""
    try:
        payload = token_service.decode_token(credentials.credentials)
        tenant_id_str = payload.get("tenant_id")
        if tenant_id_str is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token: missing tenant_id"
            )
        return UUID(tenant_id_str)
    except (ValueError, TypeError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token format"
        )