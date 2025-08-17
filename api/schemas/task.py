"""Task API schemas."""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field
from uuid import UUID

from domain.entities.task import TaskStatus, TaskPriority


class TaskCreate(BaseModel):
    """Task creation request schema."""
    title: str = Field(..., min_length=2, max_length=255)
    description: str = Field("", max_length=5000)
    project_id: UUID
    assigned_to_id: Optional[UUID] = None
    priority: TaskPriority = TaskPriority.MEDIUM
    due_date: Optional[datetime] = None


class TaskUpdate(BaseModel):
    """Task update request schema."""
    title: Optional[str] = Field(None, min_length=2, max_length=255)
    description: Optional[str] = Field(None, max_length=5000)
    status: Optional[TaskStatus] = None
    priority: Optional[TaskPriority] = None
    assigned_to_id: Optional[UUID] = None
    due_date: Optional[datetime] = None


class TaskResponse(BaseModel):
    """Task response schema."""
    id: UUID
    title: str
    description: str
    project_id: UUID
    tenant_id: UUID
    created_by_id: UUID
    assigned_to_id: Optional[UUID]
    status: TaskStatus
    priority: TaskPriority
    due_date: Optional[datetime]
    completed_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class TaskListResponse(BaseModel):
    """Task list response schema."""
    tasks: List[TaskResponse]
    total: int
    limit: int
    offset: int