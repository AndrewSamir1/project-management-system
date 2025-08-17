"""Domain exceptions module."""

from .base import DomainException
from .auth import AuthenticationError, AuthorizationError
from .business import (
    EntityNotFoundError,
    DuplicateEntityError,
    InvalidOperationError,
    ValidationError
)

__all__ = [
    "DomainException",
    "AuthenticationError", 
    "AuthorizationError",
    "EntityNotFoundError",
    "DuplicateEntityError", 
    "InvalidOperationError",
    "ValidationError"
]