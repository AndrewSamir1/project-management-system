"""Business logic exceptions."""

from .base import DomainException


class EntityNotFoundError(DomainException):
    """Raised when an entity is not found."""
    pass


class DuplicateEntityError(DomainException):
    """Raised when trying to create a duplicate entity."""
    pass


class InvalidOperationError(DomainException):
    """Raised when an operation is not valid in the current context."""
    pass


class ValidationError(DomainException):
    """Raised when entity validation fails."""
    pass