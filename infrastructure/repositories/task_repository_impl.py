"""Task repository implementation."""

from datetime import datetime
from typing import List
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import and_

from .base_repository_impl import BaseRepositoryImpl
from ..database.models.task import TaskModel
from domain.entities.task import Task, TaskStatus
from domain.repositories.task_repository import TaskRepository


class TaskRepositoryImpl(BaseRepositoryImpl[Task, TaskModel], TaskRepository):
    """SQLAlchemy implementation of TaskRepository."""
    
    def __init__(self, session: AsyncSession):
        super().__init__(session, TaskModel, Task)
    
    def _model_to_entity(self, model: TaskModel) -> Task:
        """Convert SQLAlchemy model to domain entity."""
        return Task(
            id=model.id,
            title=model.title,
            description=model.description,
            project_id=model.project_id,
            tenant_id=model.tenant_id,
            created_by_id=model.created_by_id,
            assigned_to_id=model.assigned_to_id,
            status=model.status,
            priority=model.priority,
            due_date=model.due_date,
            completed_at=model.completed_at,
            created_at=model.created_at,
            updated_at=model.updated_at
        )
    
    def _entity_to_model(self, entity: Task) -> TaskModel:
        """Convert domain entity to SQLAlchemy model."""
        return TaskModel(
            id=entity.id,
            title=entity.title,
            description=entity.description,
            project_id=entity.project_id,
            tenant_id=entity.tenant_id,
            created_by_id=entity.created_by_id,
            assigned_to_id=entity.assigned_to_id,
            status=entity.status,
            priority=entity.priority,
            due_date=entity.due_date,
            completed_at=entity.completed_at,
            created_at=entity.created_at,
            updated_at=entity.updated_at
        )
    
    def _update_model_from_entity(self, model: TaskModel, entity: Task) -> TaskModel:
        """Update SQLAlchemy model with data from domain entity."""
        model.title = entity.title
        model.description = entity.description
        model.assigned_to_id = entity.assigned_to_id
        model.status = entity.status
        model.priority = entity.priority
        model.due_date = entity.due_date
        model.completed_at = entity.completed_at
        model.updated_at = entity.updated_at
        return model
    
    async def get_by_project(self, project_id: UUID, tenant_id: UUID, limit: int = 100, offset: int = 0) -> List[Task]:
        """Get tasks by project ID within a tenant."""
        result = await self.session.execute(
            select(TaskModel)
            .where(
                and_(
                    TaskModel.project_id == project_id,
                    TaskModel.tenant_id == tenant_id
                )
            )
            .offset(offset)
            .limit(limit)
        )
        models = result.scalars().all()
        return [self._model_to_entity(model) for model in models]
    
    async def get_by_assignee(self, assignee_id: UUID, tenant_id: UUID, limit: int = 100, offset: int = 0) -> List[Task]:
        """Get tasks assigned to a user within a tenant."""
        result = await self.session.execute(
            select(TaskModel)
            .where(
                and_(
                    TaskModel.assigned_to_id == assignee_id,
                    TaskModel.tenant_id == tenant_id
                )
            )
            .offset(offset)
            .limit(limit)
        )
        models = result.scalars().all()
        return [self._model_to_entity(model) for model in models]
    
    async def get_by_status(self, status: TaskStatus, tenant_id: UUID, limit: int = 100, offset: int = 0) -> List[Task]:
        """Get tasks by status within a tenant."""
        result = await self.session.execute(
            select(TaskModel)
            .where(
                and_(
                    TaskModel.status == status,
                    TaskModel.tenant_id == tenant_id
                )
            )
            .offset(offset)
            .limit(limit)
        )
        models = result.scalars().all()
        return [self._model_to_entity(model) for model in models]
    
    async def get_overdue_tasks(self, tenant_id: UUID, limit: int = 100, offset: int = 0) -> List[Task]:
        """Get overdue tasks within a tenant."""
        current_time = datetime.utcnow()
        result = await self.session.execute(
            select(TaskModel)
            .where(
                and_(
                    TaskModel.tenant_id == tenant_id,
                    TaskModel.due_date < current_time,
                    TaskModel.status.not_in([TaskStatus.COMPLETED, TaskStatus.CANCELLED])
                )
            )
            .offset(offset)
            .limit(limit)
        )
        models = result.scalars().all()
        return [self._model_to_entity(model) for model in models]