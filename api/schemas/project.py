"""Project API schemas."""

from datetime import datetime
from typing import List, Optional, Set
from pydantic import BaseModel, Field
from uuid import UUID

from domain.entities.project import ProjectStatus


class ProjectCreate(BaseModel):
    """Project creation request schema."""
    name: str = Field(..., min_length=2, max_length=255)
    description: str = Field("", max_length=5000)
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    member_ids: Set[UUID] = Field(default_factory=set)


class ProjectUpdate(BaseModel):
    """Project update request schema."""
    name: Optional[str] = Field(None, min_length=2, max_length=255)
    description: Optional[str] = Field(None, max_length=5000)
    status: Optional[ProjectStatus] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    member_ids: Optional[Set[UUID]] = None


class ProjectResponse(BaseModel):
    """Project response schema."""
    id: UUID
    name: str
    description: str
    tenant_id: UUID
    owner_id: UUID
    status: ProjectStatus
    start_date: Optional[datetime]
    end_date: Optional[datetime]
    member_ids: Set[UUID]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ProjectListResponse(BaseModel):
    """Project list response schema."""
    projects: List[ProjectResponse]
    total: int
    limit: int
    offset: int