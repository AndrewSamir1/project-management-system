"""Tenant repository implementation."""

from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from .base_repository_impl import BaseRepositoryImpl
from ..database.models.tenant import TenantModel
from domain.entities.tenant import Tenant
from domain.repositories.tenant_repository import TenantRepository


class TenantRepositoryImpl(BaseRepositoryImpl[Tenant, TenantModel], TenantRepository):
    """SQLAlchemy implementation of TenantRepository."""
    
    def __init__(self, session: AsyncSession):
        super().__init__(session, TenantModel, Tenant)
    
    def _model_to_entity(self, model: TenantModel) -> Tenant:
        """Convert SQLAlchemy model to domain entity."""
        return Tenant(
            id=model.id,
            name=model.name,
            domain=model.domain,
            is_active=model.is_active,
            created_at=model.created_at,
            updated_at=model.updated_at
        )
    
    def _entity_to_model(self, entity: Tenant) -> TenantModel:
        """Convert domain entity to SQLAlchemy model."""
        return TenantModel(
            id=entity.id,
            name=entity.name,
            domain=entity.domain,
            is_active=entity.is_active,
            created_at=entity.created_at,
            updated_at=entity.updated_at
        )
    
    def _update_model_from_entity(self, model: TenantModel, entity: Tenant) -> TenantModel:
        """Update SQLAlchemy model with data from domain entity."""
        model.name = entity.name
        model.domain = entity.domain
        model.is_active = entity.is_active
        model.updated_at = entity.updated_at
        return model
    
    async def get_by_domain(self, domain: str) -> Optional[Tenant]:
        """Get tenant by domain."""
        result = await self.session.execute(
            select(TenantModel).where(TenantModel.domain == domain.lower())
        )
        model = result.scalar_one_or_none()
        return self._model_to_entity(model) if model else None
    
    async def get_by_name(self, name: str) -> Optional[Tenant]:
        """Get tenant by name."""
        result = await self.session.execute(
            select(TenantModel).where(TenantModel.name == name)
        )
        model = result.scalar_one_or_none()
        return self._model_to_entity(model) if model else None