"""Authentication use cases."""

from typing import Dict, Optional
from uuid import UUID

from ..interfaces.password_service import PasswordService
from ..interfaces.token_service import TokenService
from domain.entities.user import User, UserRole
from domain.entities.tenant import Tenant
from domain.repositories.user_repository import UserRepository
from domain.repositories.tenant_repository import TenantRepository
from domain.exceptions.auth import AuthenticationError, AuthorizationError
from domain.exceptions.business import DuplicateEntityError, ValidationError


class LoginUseCase:
    """Use case for user authentication."""
    
    def __init__(
        self,
        user_repository: UserRepository,
        password_service: PasswordService,
        token_service: TokenService
    ):
        self.user_repository = user_repository
        self.password_service = password_service
        self.token_service = token_service
    
    async def execute(self, email: str, password: str) -> Dict:
        """
        Authenticate user and return access token.
        
        Args:
            email: User email
            password: Plain text password
            
        Returns:
            Dictionary containing access token and user info
            
        Raises:
            AuthenticationError: If authentication fails
        """
        if not email or not password:
            raise AuthenticationError("Email and password are required")
        
        # Get user by email
        user = await self.user_repository.get_by_email(email.lower().strip())
        if not user:
            raise AuthenticationError("Invalid email or password")
        
        # Verify password
        if not self.password_service.verify_password(password, user.hashed_password):
            raise AuthenticationError("Invalid email or password")
        
        # Check if user is active
        if not user.is_active:
            raise AuthenticationError("Account is deactivated")
        
        # Generate access token
        access_token = self.token_service.create_access_token(
            user_id=user.id,
            tenant_id=user.tenant_id,
            additional_claims={"role": user.role.value}
        )
        
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user": {
                "id": str(user.id),
                "email": user.email,
                "username": user.username,
                "full_name": user.full_name,
                "role": user.role.value,
                "tenant_id": str(user.tenant_id),
                "is_active": user.is_active,
                "is_verified": user.is_verified
            }
        }


class RegisterUseCase:
    """Use case for user registration."""
    
    def __init__(
        self,
        user_repository: UserRepository,
        tenant_repository: TenantRepository,
        password_service: PasswordService,
        token_service: TokenService
    ):
        self.user_repository = user_repository
        self.tenant_repository = tenant_repository
        self.password_service = password_service
        self.token_service = token_service
    
    async def execute(
        self,
        email: str,
        username: str,
        password: str,
        first_name: str = "",
        last_name: str = "",
        tenant_name: str = "",
        tenant_domain: str = "",
        create_tenant: bool = True
    ) -> Dict:
        """
        Register a new user and optionally create a tenant.
        
        Args:
            email: User email
            username: Username
            password: Plain text password
            first_name: User's first name
            last_name: User's last name
            tenant_name: Tenant name (if creating new tenant)
            tenant_domain: Tenant domain (if creating new tenant)
            create_tenant: Whether to create a new tenant
            
        Returns:
            Dictionary containing access token and user info
            
        Raises:
            DuplicateEntityError: If user already exists
            ValidationError: If input validation fails
        """
        if not email or not username or not password:
            raise ValidationError("Email, username, and password are required")
        
        if len(password) < 8:
            raise ValidationError("Password must be at least 8 characters long")
        
        # Check if user already exists
        if await self.user_repository.exists_by_email(email):
            raise DuplicateEntityError("User with this email already exists")
        
        if await self.user_repository.exists_by_username(username):
            raise DuplicateEntityError("User with this username already exists")
        
        tenant_id = None
        
        if create_tenant:
            # Create new tenant
            if not tenant_name or not tenant_domain:
                raise ValidationError("Tenant name and domain are required when creating a tenant")
            
            # Check if tenant domain already exists
            existing_tenant = await self.tenant_repository.get_by_domain(tenant_domain)
            if existing_tenant:
                raise DuplicateEntityError("Tenant with this domain already exists")
            
            tenant = Tenant(name=tenant_name, domain=tenant_domain)
            tenant = await self.tenant_repository.create(tenant)
            tenant_id = tenant.id
        
        if not tenant_id:
            raise ValidationError("Tenant ID is required")
        
        # Hash password
        hashed_password = self.password_service.hash_password(password)
        
        # Create user (first user in tenant becomes admin)
        existing_users = await self.user_repository.get_by_tenant(tenant_id, limit=1)
        role = UserRole.ADMIN if not existing_users else UserRole.MEMBER
        
        user = User(
            email=email,
            username=username,
            hashed_password=hashed_password,
            tenant_id=tenant_id,
            first_name=first_name,
            last_name=last_name,
            role=role
        )
        
        user = await self.user_repository.create(user)
        
        # Generate access token
        access_token = self.token_service.create_access_token(
            user_id=user.id,
            tenant_id=user.tenant_id,
            additional_claims={"role": user.role.value}
        )
        
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user": {
                "id": str(user.id),
                "email": user.email,
                "username": user.username,
                "full_name": user.full_name,
                "role": user.role.value,
                "tenant_id": str(user.tenant_id),
                "is_active": user.is_active,
                "is_verified": user.is_verified
            }
        }