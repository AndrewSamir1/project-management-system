"""Tenant entity for multi-tenant architecture."""

from datetime import datetime
from typing import Optional
from uuid import UUID

from .base import BaseEntity


class Tenant(BaseEntity):
    """Tenant entity representing an organization/company."""
    
    def __init__(
        self,
        name: str,
        domain: str,
        id: Optional[UUID] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None,
        is_active: bool = True
    ):
        super().__init__(id, created_at, updated_at)
        self.name = self._validate_name(name)
        self.domain = self._validate_domain(domain)
        self.is_active = is_active
    
    def _validate_name(self, name: str) -> str:
        """Validate tenant name."""
        if not name or not name.strip():
            raise ValueError("Tenant name cannot be empty")
        if len(name.strip()) < 2:
            raise ValueError("Tenant name must be at least 2 characters long")
        return name.strip()
    
    def _validate_domain(self, domain: str) -> str:
        """Validate tenant domain."""
        if not domain or not domain.strip():
            raise ValueError("Tenant domain cannot be empty")
        domain = domain.strip().lower()
        if not all(c.isalnum() or c in '-._' for c in domain):
            raise ValueError("Tenant domain contains invalid characters")
        return domain
    
    def deactivate(self) -> None:
        """Deactivate the tenant."""
        self.is_active = False
        self.update_timestamp()
    
    def activate(self) -> None:
        """Activate the tenant."""
        self.is_active = True
        self.update_timestamp()
    
    def update_info(self, name: str, domain: str) -> None:
        """Update tenant information."""
        self.name = self._validate_name(name)
        self.domain = self._validate_domain(domain)
        self.update_timestamp()