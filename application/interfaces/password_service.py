"""Password service interface."""

from abc import ABC, abstractmethod


class PasswordService(ABC):
    """Interface for password hashing and verification operations."""
    
    @abstractmethod
    def hash_password(self, password: str) -> str:
        """Hash a plain text password."""
        pass
    
    @abstractmethod
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verify a plain text password against a hashed password."""
        pass