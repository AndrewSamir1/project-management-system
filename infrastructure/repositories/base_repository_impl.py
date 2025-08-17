"""Base repository implementation."""

from typing import List, Optional, TypeVar, Generic, Type
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import delete

from domain.entities.base import BaseEntity
from domain.repositories.base_repository import BaseRepository

T = TypeVar('T', bound=BaseEntity)
M = TypeVar('M')  # Model type


class BaseRepositoryImpl(BaseRepository[T], Generic[T, M]):
    """Base repository implementation with common CRUD operations."""
    
    def __init__(self, session: AsyncSession, model_class: Type[M], entity_class: Type[T]):
        self.session = session
        self.model_class = model_class
        self.entity_class = entity_class
    
    def _model_to_entity(self, model: M) -> T:
        """Convert SQLAlchemy model to domain entity."""
        raise NotImplementedError("Subclasses must implement _model_to_entity")
    
    def _entity_to_model(self, entity: T) -> M:
        """Convert domain entity to SQLAlchemy model."""
        raise NotImplementedError("Subclasses must implement _entity_to_model")
    
    def _update_model_from_entity(self, model: M, entity: T) -> M:
        """Update SQLAlchemy model with data from domain entity."""
        raise NotImplementedError("Subclasses must implement _update_model_from_entity")
    
    async def create(self, entity: T) -> T:
        """Create a new entity."""
        model = self._entity_to_model(entity)
        self.session.add(model)
        await self.session.flush()
        await self.session.refresh(model)
        return self._model_to_entity(model)
    
    async def get_by_id(self, entity_id: UUID) -> Optional[T]:
        """Get entity by ID."""
        result = await self.session.execute(
            select(self.model_class).where(self.model_class.id == entity_id)
        )
        model = result.scalar_one_or_none()
        return self._model_to_entity(model) if model else None
    
    async def update(self, entity: T) -> T:
        """Update an existing entity."""
        result = await self.session.execute(
            select(self.model_class).where(self.model_class.id == entity.id)
        )
        model = result.scalar_one_or_none()
        if not model:
            raise ValueError(f"Entity with ID {entity.id} not found")
        
        model = self._update_model_from_entity(model, entity)
        await self.session.flush()
        await self.session.refresh(model)
        return self._model_to_entity(model)
    
    async def delete(self, entity_id: UUID) -> bool:
        """Delete an entity by ID."""
        result = await self.session.execute(
            delete(self.model_class).where(self.model_class.id == entity_id)
        )
        return result.rowcount > 0
    
    async def list_all(self, limit: int = 100, offset: int = 0) -> List[T]:
        """List all entities with pagination."""
        result = await self.session.execute(
            select(self.model_class).offset(offset).limit(limit)
        )
        models = result.scalars().all()
        return [self._model_to_entity(model) for model in models]