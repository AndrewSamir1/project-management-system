"""Test service implementations."""

import pytest
import time
from datetime import datetime, timedelta
from uuid import uuid4, UUID
from jose import jwt

from infrastructure.auth.password_service_impl import PasswordServiceImpl
from infrastructure.auth.token_service_impl import TokenServiceImpl
from config import settings


class TestPasswordService:
    """Test password service implementation."""
    
    def test_hash_password(self):
        """Test password hashing."""
        # Setup
        password_service = PasswordServiceImpl()
        plain_password = "secure_password"
        
        # Execute
        hashed_password = password_service.hash_password(plain_password)
        
        # Assert
        assert hashed_password != plain_password
        assert len(hashed_password) > 20  # Hashed password should be longer
        
        # Verify hash works with verification
        assert password_service.verify_password(plain_password, hashed_password) is True
    
    def test_verify_password_success(self):
        """Test successful password verification."""
        # Setup
        password_service = PasswordServiceImpl()
        plain_password = "secure_password"
        hashed_password = password_service.hash_password(plain_password)
        
        # Execute and Assert
        assert password_service.verify_password(plain_password, hashed_password) is True
    
    def test_verify_password_failure(self):
        """Test failed password verification."""
        # Setup
        password_service = PasswordServiceImpl()
        plain_password = "secure_password"
        wrong_password = "wrong_password"
        hashed_password = password_service.hash_password(plain_password)
        
        # Execute and Assert
        assert password_service.verify_password(wrong_password, hashed_password) is False
    
    def test_different_passwords_different_hashes(self):
        """Test that different passwords produce different hashes."""
        # Setup
        password_service = PasswordServiceImpl()
        password1 = "password1"
        password2 = "password2"
        
        # Execute
        hash1 = password_service.hash_password(password1)
        hash2 = password_service.hash_password(password2)
        
        # Assert
        assert hash1 != hash2
    
    def test_same_password_different_hashes(self):
        """Test that same password produces different hashes (due to salt)."""
        # Setup
        password_service = PasswordServiceImpl()
        password = "same_password"
        
        # Execute
        hash1 = password_service.hash_password(password)
        hash2 = password_service.hash_password(password)
        
        # Assert
        assert hash1 != hash2  # Different salts should produce different hashes


class TestTokenService:
    """Test token service implementation."""
    
    @pytest.fixture
    def token_service(self):
        """Create token service instance."""
        return TokenServiceImpl()
    
    @pytest.fixture
    def user_data(self):
        """Create test user data."""
        return {
            "user_id": uuid4(),
            "tenant_id": uuid4(),
            "role": "admin"
        }
    
    def test_create_access_token(self, token_service, user_data):
        """Test creating an access token."""
        # Execute
        token = token_service.create_access_token(
            user_id=user_data["user_id"],
            tenant_id=user_data["tenant_id"],
            additional_claims={"role": user_data["role"]}
        )
        
        # Assert
        assert token is not None
        assert isinstance(token, str)
        
        # Decode and verify token
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm]
        )
        
        assert payload["sub"] == str(user_data["user_id"])
        assert payload["tenant_id"] == str(user_data["tenant_id"])
        assert payload["role"] == user_data["role"]
        assert payload["type"] == "access_token"
        assert "exp" in payload
        assert "iat" in payload
    
    def test_decode_token(self, token_service, user_data):
        """Test decoding a token."""
        # Create token
        token = token_service.create_access_token(
            user_id=user_data["user_id"],
            tenant_id=user_data["tenant_id"],
            additional_claims={"role": user_data["role"]}
        )
        
        # Execute
        payload = token_service.decode_token(token)
        
        # Assert
        assert payload["sub"] == str(user_data["user_id"])
        assert payload["tenant_id"] == str(user_data["tenant_id"])
        assert payload["role"] == user_data["role"]
    
    def test_decode_invalid_token(self, token_service):
        """Test decoding an invalid token."""
        # Execute and Assert
        with pytest.raises(ValueError, match="Invalid token"):
            token_service.decode_token("invalid_token")
    
    def test_is_token_valid(self, token_service, user_data):
        """Test token validation."""
        # Create token
        token = token_service.create_access_token(
            user_id=user_data["user_id"],
            tenant_id=user_data["tenant_id"]
        )
        
        # Execute and Assert
        assert token_service.is_token_valid(token) is True
        assert token_service.is_token_valid("invalid_token") is False
    
    def test_get_token_expiry(self, token_service, user_data):
        """Test getting token expiry."""
        # Create token
        token = token_service.create_access_token(
            user_id=user_data["user_id"],
            tenant_id=user_data["tenant_id"]
        )
        
        # Execute
        expiry = token_service.get_token_expiry(token)
        
        # Assert
        assert expiry is not None
        assert isinstance(expiry, datetime)
        
        # Check expiry time is approximately correct (within 1 minute)
        expected_expiry = datetime.utcnow() + timedelta(minutes=settings.access_token_expire_minutes)
        difference = abs((expected_expiry - expiry).total_seconds())
        assert difference < 60  # Within 1 minute
    
    def test_token_expiration(self, token_service, user_data, monkeypatch):
        """Test token expiration."""
        # Override settings for a short-lived token
        original_expire_minutes = settings.access_token_expire_minutes
        monkeypatch.setattr(settings, "access_token_expire_minutes", 0.05)  # 3 seconds
        
        # Create token
        token = token_service.create_access_token(
            user_id=user_data["user_id"],
            tenant_id=user_data["tenant_id"]
        )
        
        # Token should be valid initially
        assert token_service.is_token_valid(token) is True
        
        # Wait for token to expire
        time.sleep(4)
        
        # Token should be invalid after expiration
        with pytest.raises(ValueError):
            token_service.decode_token(token)
        
        assert token_service.is_token_valid(token) is False
        
        # Restore original setting
        monkeypatch.setattr(settings, "access_token_expire_minutes", original_expire_minutes)