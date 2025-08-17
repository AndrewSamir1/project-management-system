"""User repository interface."""

from abc import abstractmethod
from typing import List, Optional
from uuid import UUID

from .base_repository import BaseRepository
from ..entities.user import User


class UserRepository(BaseRepository[User]):
    """Repository interface for user operations."""
    
    @abstractmethod
    async def get_by_email(self, email: str) -> Optional[User]:
        """Get user by email."""
        pass
    
    @abstractmethod
    async def get_by_username(self, username: str) -> Optional[User]:
        """Get user by username."""
        pass
    
    @abstractmethod
    async def get_by_tenant(self, tenant_id: UUID, limit: int = 100, offset: int = 0) -> List[User]:
        """Get users by tenant ID."""
        pass
    
    @abstractmethod
    async def exists_by_email(self, email: str) -> bool:
        """Check if user exists by email."""
        pass
    
    @abstractmethod
    async def exists_by_username(self, username: str) -> bool:
        """Check if user exists by username."""
        pass