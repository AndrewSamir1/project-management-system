"""Tenant SQLAlchemy model."""

from sqlalchemy import String, Boolean, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..base import Base


class TenantModel(Base):
    """SQLAlchemy model for tenants."""
    
    __tablename__ = "tenants"
    
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    domain: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    
    # Relationships
    users: Mapped[list["UserModel"]] = relationship("UserModel", back_populates="tenant", cascade="all, delete-orphan")
    projects: Mapped[list["ProjectModel"]] = relationship("ProjectModel", back_populates="tenant", cascade="all, delete-orphan")
    tasks: Mapped[list["TaskModel"]] = relationship("TaskModel", back_populates="tenant", cascade="all, delete-orphan")
    
    # Indexes
    __table_args__ = (
        Index("idx_tenant_domain", "domain"),
        Index("idx_tenant_name", "name"),
    )