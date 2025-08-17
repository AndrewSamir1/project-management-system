"""Task SQLAlchemy model."""

from datetime import datetime
from typing import Optional
from sqlalchemy import String, Text, DateTime, ForeignKey, Index, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..base import Base
from domain.entities.task import TaskStatus, TaskPriority


class TaskModel(Base):
    """SQLAlchemy model for tasks."""
    
    __tablename__ = "tasks"
    
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    status: Mapped[TaskStatus] = mapped_column(SQLEnum(TaskStatus), default=TaskStatus.TODO, nullable=False)
    priority: Mapped[TaskPriority] = mapped_column(SQLEnum(TaskPriority), default=TaskPriority.MEDIUM, nullable=False)
    due_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    
    # Foreign keys
    tenant_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    project_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    created_by_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    assigned_to_id: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )
    
    # Relationships
    tenant: Mapped["TenantModel"] = relationship("TenantModel", back_populates="tasks")
    project: Mapped["ProjectModel"] = relationship("ProjectModel", back_populates="tasks")
    created_by: Mapped["UserModel"] = relationship("UserModel", back_populates="created_tasks", foreign_keys=[created_by_id])
    assigned_to: Mapped[Optional["UserModel"]] = relationship("UserModel", back_populates="assigned_tasks", foreign_keys=[assigned_to_id])
    
    # Indexes
    __table_args__ = (
        Index("idx_task_tenant", "tenant_id"),
        Index("idx_task_project", "project_id"),
        Index("idx_task_created_by", "created_by_id"),
        Index("idx_task_assigned_to", "assigned_to_id"),
        Index("idx_task_tenant_status", "tenant_id", "status"),
        Index("idx_task_tenant_priority", "tenant_id", "priority"),
        Index("idx_task_due_date", "due_date"),
        Index("idx_task_title", "title"),
    )