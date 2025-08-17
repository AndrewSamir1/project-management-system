"""Base domain exception."""


class DomainException(Exception):
    """Base exception for domain layer errors."""
    
    def __init__(self, message: str, details: dict = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}
    
    def __str__(self) -> str:
        return self.message