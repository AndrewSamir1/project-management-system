"""User SQLAlchemy model."""

from sqlalchemy import String, Boolean, ForeignKey, Index, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..base import Base
from domain.entities.user import UserRole


class UserModel(Base):
    """SQLAlchemy model for users."""
    
    __tablename__ = "users"
    
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    username: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    first_name: Mapped[str] = mapped_column(String(100), default="", nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), default="", nullable=False)
    role: Mapped[UserRole] = mapped_column(SQLEnum(UserRole), default=UserRole.MEMBER, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    
    # Foreign keys
    tenant_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    
    # Relationships
    tenant: Mapped["TenantModel"] = relationship("TenantModel", back_populates="users")
    owned_projects: Mapped[list["ProjectModel"]] = relationship("ProjectModel", back_populates="owner", foreign_keys="ProjectModel.owner_id")
    created_tasks: Mapped[list["TaskModel"]] = relationship("TaskModel", back_populates="created_by", foreign_keys="TaskModel.created_by_id")
    assigned_tasks: Mapped[list["TaskModel"]] = relationship("TaskModel", back_populates="assigned_to", foreign_keys="TaskModel.assigned_to_id")
    
    # Indexes
    __table_args__ = (
        Index("idx_user_email", "email"),
        Index("idx_user_username", "username"),
        Index("idx_user_tenant", "tenant_id"),
        Index("idx_user_tenant_email", "tenant_id", "email"),
    )