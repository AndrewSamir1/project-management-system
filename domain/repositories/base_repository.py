"""Base repository interface."""

from abc import ABC, abstractmethod
from typing import List, Optional, TypeVar, Generic
from uuid import UUID

from ..entities.base import BaseEntity

T = TypeVar('T', bound=BaseEntity)


class BaseRepository(ABC, Generic[T]):
    """Base repository interface for common CRUD operations."""
    
    @abstractmethod
    async def create(self, entity: T) -> T:
        """Create a new entity."""
        pass
    
    @abstractmethod
    async def get_by_id(self, entity_id: UUID) -> Optional[T]:
        """Get entity by ID."""
        pass
    
    @abstractmethod
    async def update(self, entity: T) -> T:
        """Update an existing entity."""
        pass
    
    @abstractmethod
    async def delete(self, entity_id: UUID) -> bool:
        """Delete an entity by ID."""
        pass
    
    @abstractmethod
    async def list_all(self, limit: int = 100, offset: int = 0) -> List[T]:
        """List all entities with pagination."""
        pass