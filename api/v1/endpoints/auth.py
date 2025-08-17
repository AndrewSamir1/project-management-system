"""Authentication endpoints."""

import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

from ...dependencies.database import get_session
from ...schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserResponse
from application.use_cases.auth import LoginUseCase, RegisterUseCase
from infrastructure.repositories.user_repository_impl import UserRepositoryImpl
from infrastructure.repositories.tenant_repository_impl import TenantRepositoryImpl
from infrastructure.auth.password_service_impl import PasswordServiceImpl
from infrastructure.auth.token_service_impl import TokenServiceImpl
from domain.exceptions.auth import AuthenticationError
from domain.exceptions.business import DuplicateEntityError, ValidationError

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/login", response_model=TokenResponse)
async def login(
    login_data: LoginRequest,
    session: AsyncSession = Depends(get_session)
):
    """
    User login endpoint.
    
    Authenticate user with email and password, return JWT token.
    """
    try:
        # Initialize dependencies
        user_repository = UserRepositoryImpl(session)
        password_service = PasswordServiceImpl()
        token_service = TokenServiceImpl()
        
        # Execute use case
        login_use_case = LoginUseCase(user_repository, password_service, token_service)
        result = await login_use_case.execute(login_data.email, login_data.password)
        
        # Convert to response schema
        user_response = UserResponse(**result["user"])
        return TokenResponse(
            access_token=result["access_token"],
            token_type=result["token_type"],
            user=user_response
        )
        
    except AuthenticationError as e:
        logger.warning(f"Authentication failed for login: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Unexpected error in login endpoint: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.post("/register", response_model=TokenResponse)
async def register(
    register_data: RegisterRequest,
    session: AsyncSession = Depends(get_session)
):
    """
    User registration endpoint.
    
    Register new user and create tenant, return JWT token.
    """
    try:
        # Initialize dependencies
        user_repository = UserRepositoryImpl(session)
        tenant_repository = TenantRepositoryImpl(session)
        password_service = PasswordServiceImpl()
        token_service = TokenServiceImpl()
        
        # Execute use case
        register_use_case = RegisterUseCase(
            user_repository,
            tenant_repository,
            password_service,
            token_service
        )
        
        result = await register_use_case.execute(
            email=register_data.email,
            username=register_data.username,
            password=register_data.password,
            first_name=register_data.first_name,
            last_name=register_data.last_name,
            tenant_name=register_data.tenant_name,
            tenant_domain=register_data.tenant_domain,
            create_tenant=True
        )
        
        # Convert to response schema
        user_response = UserResponse(**result["user"])
        return TokenResponse(
            access_token=result["access_token"],
            token_type=result["token_type"],
            user=user_response
        )
        
    except DuplicateEntityError as e:
        logger.warning(f"Registration failed - duplicate entity: {e}")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e)
        )
    except ValidationError as e:
        logger.warning(f"Registration failed - validation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Unexpected error in register endpoint: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )