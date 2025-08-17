"""User entity for authentication and authorization."""

from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID

from .base import BaseEntity


class UserRole(Enum):
    """User roles for role-based access control."""
    ADMIN = "admin"
    MANAGER = "manager"
    MEMBER = "member"


class User(BaseEntity):
    """User entity representing a system user."""
    
    def __init__(
        self,
        email: str,
        username: str,
        hashed_password: str,
        tenant_id: UUID,
        first_name: str = "",
        last_name: str = "",
        role: UserRole = UserRole.MEMBER,
        id: Optional[UUID] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None,
        is_active: bool = True,
        is_verified: bool = False
    ):
        super().__init__(id, created_at, updated_at)
        self.email = self._validate_email(email)
        self.username = self._validate_username(username)
        self.hashed_password = hashed_password
        self.tenant_id = tenant_id
        self.first_name = first_name.strip()
        self.last_name = last_name.strip()
        self.role = role
        self.is_active = is_active
        self.is_verified = is_verified
    
    def _validate_email(self, email: str) -> str:
        """Validate email format."""
        if not email or not email.strip():
            raise ValueError("Email cannot be empty")
        email = email.strip().lower()
        if "@" not in email or "." not in email:
            raise ValueError("Invalid email format")
        return email
    
    def _validate_username(self, username: str) -> str:
        """Validate username."""
        if not username or not username.strip():
            raise ValueError("Username cannot be empty")
        username = username.strip()
        if len(username) < 3:
            raise ValueError("Username must be at least 3 characters long")
        if not username.replace("_", "").replace("-", "").isalnum():
            raise ValueError("Username can only contain letters, numbers, hyphens, and underscores")
        return username
    
    @property
    def full_name(self) -> str:
        """Get user's full name."""
        return f"{self.first_name} {self.last_name}".strip() or self.username
    
    def verify_email(self) -> None:
        """Mark user's email as verified."""
        self.is_verified = True
        self.update_timestamp()
    
    def deactivate(self) -> None:
        """Deactivate the user."""
        self.is_active = False
        self.update_timestamp()
    
    def activate(self) -> None:
        """Activate the user."""
        self.is_active = True
        self.update_timestamp()
    
    def update_role(self, role: UserRole) -> None:
        """Update user role."""
        self.role = role
        self.update_timestamp()
    
    def update_profile(self, first_name: str = None, last_name: str = None) -> None:
        """Update user profile information."""
        if first_name is not None:
            self.first_name = first_name.strip()
        if last_name is not None:
            self.last_name = last_name.strip()
        self.update_timestamp()
    
    def is_admin(self) -> bool:
        """Check if user is an admin."""
        return self.role == UserRole.ADMIN
    
    def is_manager(self) -> bool:
        """Check if user is a manager."""
        return self.role == UserRole.MANAGER
    
    def can_manage_projects(self) -> bool:
        """Check if user can manage projects."""
        return self.role in [UserRole.ADMIN, UserRole.MANAGER]