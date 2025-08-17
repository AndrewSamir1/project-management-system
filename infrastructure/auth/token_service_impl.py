"""JWT token service implementation."""

from datetime import datetime, timedelta
from typing import Dict, Optional
from uuid import UUID

from jose import JWTError, jwt

from application.interfaces.token_service import TokenService
from config import settings


class TokenServiceImpl(TokenService):
    """Implementation of token service using PyJWT."""
    
    def create_access_token(self, user_id: UUID, tenant_id: UUID, additional_claims: Dict = None) -> str:
        """Create an access token."""
        now = datetime.utcnow()
        expire = now + timedelta(minutes=settings.access_token_expire_minutes)
        
        payload = {
            "sub": str(user_id),
            "tenant_id": str(tenant_id),
            "iat": now,
            "exp": expire,
            "type": "access_token"
        }
        
        if additional_claims:
            payload.update(additional_claims)
        
        return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)
    
    def decode_token(self, token: str) -> Dict:
        """Decode and validate a token."""
        try:
            payload = jwt.decode(
                token, 
                settings.secret_key, 
                algorithms=[settings.algorithm]
            )
            return payload
        except JWTError as e:
            raise ValueError(f"Invalid token: {e}")
    
    def is_token_valid(self, token: str) -> bool:
        """Check if token is valid."""
        try:
            self.decode_token(token)
            return True
        except ValueError:
            return False
    
    def get_token_expiry(self, token: str) -> Optional[datetime]:
        """Get token expiration time."""
        try:
            payload = self.decode_token(token)
            exp_timestamp = payload.get("exp")
            if exp_timestamp:
                return datetime.fromtimestamp(exp_timestamp)
            return None
        except ValueError:
            return None