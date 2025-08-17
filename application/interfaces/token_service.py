"""Token service interface."""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Dict, Optional
from uuid import UUID


class TokenService(ABC):
    """Interface for JWT token operations."""
    
    @abstractmethod
    def create_access_token(self, user_id: UUID, tenant_id: UUID, additional_claims: Dict = None) -> str:
        """Create an access token."""
        pass
    
    @abstractmethod
    def decode_token(self, token: str) -> Dict:
        """Decode and validate a token."""
        pass
    
    @abstractmethod
    def is_token_valid(self, token: str) -> bool:
        """Check if token is valid."""
        pass
    
    @abstractmethod
    def get_token_expiry(self, token: str) -> Optional[datetime]:
        """Get token expiration time."""
        pass