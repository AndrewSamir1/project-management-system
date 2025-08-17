"""Project entity for project management."""

from datetime import datetime
from enum import Enum
from typing import Optional, Set
from uuid import UUID

from .base import BaseEntity


class ProjectStatus(Enum):
    """Project status enumeration."""
    ACTIVE = "active"
    ON_HOLD = "on_hold"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class Project(BaseEntity):
    """Project entity representing a project within a tenant."""
    
    def __init__(
        self,
        name: str,
        description: str,
        tenant_id: UUID,
        owner_id: UUID,
        status: ProjectStatus = ProjectStatus.ACTIVE,
        id: Optional[UUID] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        member_ids: Optional[Set[UUID]] = None
    ):
        super().__init__(id, created_at, updated_at)
        self.name = self._validate_name(name)
        self.description = description.strip()
        self.tenant_id = tenant_id
        self.owner_id = owner_id
        self.status = status
        self.start_date = start_date
        self.end_date = end_date
        self.member_ids = member_ids or set()
    
    def _validate_name(self, name: str) -> str:
        """Validate project name."""
        if not name or not name.strip():
            raise ValueError("Project name cannot be empty")
        name = name.strip()
        if len(name) < 2:
            raise ValueError("Project name must be at least 2 characters long")
        return name
    
    def _validate_dates(self) -> None:
        """Validate start and end dates."""
        if self.start_date and self.end_date:
            if self.start_date >= self.end_date:
                raise ValueError("Start date must be before end date")
    
    def update_info(
        self,
        name: Optional[str] = None,
        description: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> None:
        """Update project information."""
        if name is not None:
            self.name = self._validate_name(name)
        if description is not None:
            self.description = description.strip()
        if start_date is not None:
            self.start_date = start_date
        if end_date is not None:
            self.end_date = end_date
        
        self._validate_dates()
        self.update_timestamp()
    
    def update_status(self, status: ProjectStatus) -> None:
        """Update project status."""
        self.status = status
        self.update_timestamp()
    
    def add_member(self, user_id: UUID) -> None:
        """Add a member to the project."""
        self.member_ids.add(user_id)
        self.update_timestamp()
    
    def remove_member(self, user_id: UUID) -> None:
        """Remove a member from the project."""
        self.member_ids.discard(user_id)
        self.update_timestamp()
    
    def is_member(self, user_id: UUID) -> bool:
        """Check if user is a project member or owner."""
        return user_id == self.owner_id or user_id in self.member_ids
    
    def is_active(self) -> bool:
        """Check if project is active."""
        return self.status == ProjectStatus.ACTIVE
    
    def complete(self) -> None:
        """Mark project as completed."""
        self.status = ProjectStatus.COMPLETED
        self.update_timestamp()
    
    def cancel(self) -> None:
        """Cancel the project."""
        self.status = ProjectStatus.CANCELLED
        self.update_timestamp()
    
    def put_on_hold(self) -> None:
        """Put project on hold."""
        self.status = ProjectStatus.ON_HOLD
        self.update_timestamp()