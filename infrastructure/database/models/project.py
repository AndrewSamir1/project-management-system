"""Project SQLAlchemy model."""

from datetime import datetime
from typing import Optional
from sqlalchemy import String, Text, DateTime, ForeignKey, Index, Table, Column, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..base import Base
from domain.entities.project import ProjectStatus


# Association table for project members
project_members = Table(
    "project_members",
    Base.metadata,
    Column("project_id", UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True),
    Column("user_id", UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    Index("idx_project_members_project", "project_id"),
    Index("idx_project_members_user", "user_id"),
)


class ProjectModel(Base):
    """SQLAlchemy model for projects."""
    
    __tablename__ = "projects"
    
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    status: Mapped[ProjectStatus] = mapped_column(SQLEnum(ProjectStatus), default=ProjectStatus.ACTIVE, nullable=False)
    start_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    end_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    
    # Foreign keys
    tenant_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    owner_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    
    # Relationships
    tenant: Mapped["TenantModel"] = relationship("TenantModel", back_populates="projects")
    owner: Mapped["UserModel"] = relationship("UserModel", back_populates="owned_projects", foreign_keys=[owner_id])
    members: Mapped[list["UserModel"]] = relationship("UserModel", secondary=project_members, lazy="selectin")
    tasks: Mapped[list["TaskModel"]] = relationship("TaskModel", back_populates="project", cascade="all, delete-orphan")
    
    # Indexes
    __table_args__ = (
        Index("idx_project_tenant", "tenant_id"),
        Index("idx_project_owner", "owner_id"),
        Index("idx_project_tenant_status", "tenant_id", "status"),
        Index("idx_project_name", "name"),
    )