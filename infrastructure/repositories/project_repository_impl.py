"""Project repository implementation."""

from typing import List
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload

from .base_repository_impl import BaseRepositoryImpl
from ..database.models.project import ProjectModel
from ..database.models.user import UserModel
from domain.entities.project import Project
from domain.repositories.project_repository import ProjectRepository


class ProjectRepositoryImpl(BaseRepositoryImpl[Project, ProjectModel], ProjectRepository):
    """SQLAlchemy implementation of ProjectRepository."""
    
    def __init__(self, session: AsyncSession):
        super().__init__(session, ProjectModel, Project)
    
    def _model_to_entity(self, model: ProjectModel) -> Project:
        """Convert SQLAlchemy model to domain entity."""
        member_ids = {member.id for member in model.members} if model.members else set()
        
        return Project(
            id=model.id,
            name=model.name,
            description=model.description,
            tenant_id=model.tenant_id,
            owner_id=model.owner_id,
            status=model.status,
            start_date=model.start_date,
            end_date=model.end_date,
            member_ids=member_ids,
            created_at=model.created_at,
            updated_at=model.updated_at
        )
    
    def _entity_to_model(self, entity: Project) -> ProjectModel:
        """Convert domain entity to SQLAlchemy model."""
        return ProjectModel(
            id=entity.id,
            name=entity.name,
            description=entity.description,
            tenant_id=entity.tenant_id,
            owner_id=entity.owner_id,
            status=entity.status,
            start_date=entity.start_date,
            end_date=entity.end_date,
            created_at=entity.created_at,
            updated_at=entity.updated_at
        )
    
    async def _update_model_from_entity(self, model: ProjectModel, entity: Project) -> ProjectModel:
        """Update SQLAlchemy model with data from domain entity."""
        model.name = entity.name
        model.description = entity.description
        model.status = entity.status
        model.start_date = entity.start_date
        model.end_date = entity.end_date
        model.updated_at = entity.updated_at
        
        # Handle member relationships
        if entity.member_ids is not None:
            # Clear existing members
            model.members.clear()
            
            # Add new members
            if entity.member_ids:
                result = await self.session.execute(
                    select(UserModel).where(UserModel.id.in_(entity.member_ids))
                )
                members = result.scalars().all()
                model.members.extend(members)
        
        return model
    
    async def get_by_id(self, entity_id: UUID) -> Project:
        """Get project by ID with members loaded."""
        result = await self.session.execute(
            select(ProjectModel)
            .options(selectinload(ProjectModel.members))
            .where(ProjectModel.id == entity_id)
        )
        model = result.scalar_one_or_none()
        return self._model_to_entity(model) if model else None
    
    async def create(self, entity: Project) -> Project:
        """Create a new project with members."""
        model = self._entity_to_model(entity)
        
        # Handle member relationships
        if entity.member_ids:
            result = await self.session.execute(
                select(UserModel).where(UserModel.id.in_(entity.member_ids))
            )
            members = result.scalars().all()
            model.members.extend(members)
        
        self.session.add(model)
        await self.session.flush()
        await self.session.refresh(model, ["members"])
        return self._model_to_entity(model)
    
    async def update(self, entity: Project) -> Project:
        """Update an existing project."""
        result = await self.session.execute(
            select(ProjectModel)
            .options(selectinload(ProjectModel.members))
            .where(ProjectModel.id == entity.id)
        )
        model = result.scalar_one_or_none()
        if not model:
            raise ValueError(f"Project with ID {entity.id} not found")
        
        model = await self._update_model_from_entity(model, entity)
        await self.session.flush()
        await self.session.refresh(model, ["members"])
        return self._model_to_entity(model)
    
    async def get_by_tenant(self, tenant_id: UUID, limit: int = 100, offset: int = 0) -> List[Project]:
        """Get projects by tenant ID."""
        result = await self.session.execute(
            select(ProjectModel)
            .options(selectinload(ProjectModel.members))
            .where(ProjectModel.tenant_id == tenant_id)
            .offset(offset)
            .limit(limit)
        )
        models = result.scalars().all()
        return [self._model_to_entity(model) for model in models]
    
    async def get_by_owner(self, owner_id: UUID, tenant_id: UUID, limit: int = 100, offset: int = 0) -> List[Project]:
        """Get projects by owner ID within a tenant."""
        result = await self.session.execute(
            select(ProjectModel)
            .options(selectinload(ProjectModel.members))
            .where(
                ProjectModel.owner_id == owner_id,
                ProjectModel.tenant_id == tenant_id
            )
            .offset(offset)
            .limit(limit)
        )
        models = result.scalars().all()
        return [self._model_to_entity(model) for model in models]
    
    async def get_by_member(self, member_id: UUID, tenant_id: UUID, limit: int = 100, offset: int = 0) -> List[Project]:
        """Get projects where user is a member within a tenant."""
        result = await self.session.execute(
            select(ProjectModel)
            .options(selectinload(ProjectModel.members))
            .join(ProjectModel.members)
            .where(
                UserModel.id == member_id,
                ProjectModel.tenant_id == tenant_id
            )
            .offset(offset)
            .limit(limit)
        )
        models = result.scalars().all()
        return [self._model_to_entity(model) for model in models]