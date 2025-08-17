"""User repository implementation."""

from typing import List, Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from .base_repository_impl import BaseRepositoryImpl
from ..database.models.user import UserModel
from domain.entities.user import User, UserRole
from domain.repositories.user_repository import UserRepository


class UserRepositoryImpl(BaseRepositoryImpl[User, UserModel], UserRepository):
    """SQLAlchemy implementation of UserRepository."""
    
    def __init__(self, session: AsyncSession):
        super().__init__(session, UserModel, User)
    
    def _model_to_entity(self, model: UserModel) -> User:
        """Convert SQLAlchemy model to domain entity."""
        return User(
            id=model.id,
            email=model.email,
            username=model.username,
            hashed_password=model.hashed_password,
            tenant_id=model.tenant_id,
            first_name=model.first_name,
            last_name=model.last_name,
            role=model.role,
            is_active=model.is_active,
            is_verified=model.is_verified,
            created_at=model.created_at,
            updated_at=model.updated_at
        )
    
    def _entity_to_model(self, entity: User) -> UserModel:
        """Convert domain entity to SQLAlchemy model."""
        return UserModel(
            id=entity.id,
            email=entity.email,
            username=entity.username,
            hashed_password=entity.hashed_password,
            tenant_id=entity.tenant_id,
            first_name=entity.first_name,
            last_name=entity.last_name,
            role=entity.role,
            is_active=entity.is_active,
            is_verified=entity.is_verified,
            created_at=entity.created_at,
            updated_at=entity.updated_at
        )
    
    def _update_model_from_entity(self, model: UserModel, entity: User) -> UserModel:
        """Update SQLAlchemy model with data from domain entity."""
        model.email = entity.email
        model.username = entity.username
        model.hashed_password = entity.hashed_password
        model.first_name = entity.first_name
        model.last_name = entity.last_name
        model.role = entity.role
        model.is_active = entity.is_active
        model.is_verified = entity.is_verified
        model.updated_at = entity.updated_at
        return model
    
    async def get_by_email(self, email: str) -> Optional[User]:
        """Get user by email."""
        result = await self.session.execute(
            select(UserModel).where(UserModel.email == email.lower())
        )
        model = result.scalar_one_or_none()
        return self._model_to_entity(model) if model else None
    
    async def get_by_username(self, username: str) -> Optional[User]:
        """Get user by username."""
        result = await self.session.execute(
            select(UserModel).where(UserModel.username == username)
        )
        model = result.scalar_one_or_none()
        return self._model_to_entity(model) if model else None
    
    async def get_by_tenant(self, tenant_id: UUID, limit: int = 100, offset: int = 0) -> List[User]:
        """Get users by tenant ID."""
        result = await self.session.execute(
            select(UserModel)
            .where(UserModel.tenant_id == tenant_id)
            .offset(offset)
            .limit(limit)
        )
        models = result.scalars().all()
        return [self._model_to_entity(model) for model in models]
    
    async def exists_by_email(self, email: str) -> bool:
        """Check if user exists by email."""
        result = await self.session.execute(
            select(UserModel.id).where(UserModel.email == email.lower())
        )
        return result.scalar_one_or_none() is not None
    
    async def exists_by_username(self, username: str) -> bool:
        """Check if user exists by username."""
        result = await self.session.execute(
            select(UserModel.id).where(UserModel.username == username)
        )
        return result.scalar_one_or_none() is not None