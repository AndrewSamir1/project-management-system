"""Task repository interface."""

from abc import abstractmethod
from typing import List, Optional
from uuid import UUID

from .base_repository import BaseRepository
from ..entities.task import Task, TaskStatus


class TaskRepository(BaseRepository[Task]):
    """Repository interface for task operations."""
    
    @abstractmethod
    async def get_by_project(self, project_id: UUID, tenant_id: UUID, limit: int = 100, offset: int = 0) -> List[Task]:
        """Get tasks by project ID within a tenant."""
        pass
    
    @abstractmethod
    async def get_by_assignee(self, assignee_id: UUID, tenant_id: UUID, limit: int = 100, offset: int = 0) -> List[Task]:
        """Get tasks assigned to a user within a tenant."""
        pass
    
    @abstractmethod
    async def get_by_status(self, status: TaskStatus, tenant_id: UUID, limit: int = 100, offset: int = 0) -> List[Task]:
        """Get tasks by status within a tenant."""
        pass
    
    @abstractmethod
    async def get_overdue_tasks(self, tenant_id: UUID, limit: int = 100, offset: int = 0) -> List[Task]:
        """Get overdue tasks within a tenant."""
        pass