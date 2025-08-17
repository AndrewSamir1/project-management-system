"""Tenant repository interface."""

from abc import abstractmethod
from typing import Optional

from .base_repository import BaseRepository
from ..entities.tenant import Tenant


class TenantRepository(BaseRepository[Tenant]):
    """Repository interface for tenant operations."""
    
    @abstractmethod
    async def get_by_domain(self, domain: str) -> Optional[Tenant]:
        """Get tenant by domain."""
        pass
    
    @abstractmethod
    async def get_by_name(self, name: str) -> Optional[Tenant]:
        """Get tenant by name."""
        pass