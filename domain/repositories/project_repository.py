"""Project repository interface."""

from abc import abstractmethod
from typing import List
from uuid import UUID

from .base_repository import BaseRepository
from ..entities.project import Project


class ProjectRepository(BaseRepository[Project]):
    """Repository interface for project operations."""
    
    @abstractmethod
    async def get_by_tenant(self, tenant_id: UUID, limit: int = 100, offset: int = 0) -> List[Project]:
        """Get projects by tenant ID."""
        pass
    
    @abstractmethod
    async def get_by_owner(self, owner_id: UUID, tenant_id: UUID, limit: int = 100, offset: int = 0) -> List[Project]:
        """Get projects by owner ID within a tenant."""
        pass
    
    @abstractmethod
    async def get_by_member(self, member_id: UUID, tenant_id: UUID, limit: int = 100, offset: int = 0) -> List[Project]:
        """Get projects where user is a member within a tenant."""
        pass