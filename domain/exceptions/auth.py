"""Authentication and authorization exceptions."""

from .base import DomainException


class AuthenticationError(DomainException):
    """Raised when authentication fails."""
    pass


class AuthorizationError(DomainException):
    """Raised when user is not authorized to perform an action."""
    pass