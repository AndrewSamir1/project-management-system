"""Task entity for task management within projects."""

from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID

from .base import BaseEntity


class TaskStatus(Enum):
    """Task status enumeration."""
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    IN_REVIEW = "in_review"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class TaskPriority(Enum):
    """Task priority enumeration."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class Task(BaseEntity):
    """Task entity representing a task within a project."""
    
    def __init__(
        self,
        title: str,
        description: str,
        project_id: UUID,
        tenant_id: UUID,
        created_by_id: UUID,
        status: TaskStatus = TaskStatus.TODO,
        priority: TaskPriority = TaskPriority.MEDIUM,
        id: Optional[UUID] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None,
        assigned_to_id: Optional[UUID] = None,
        due_date: Optional[datetime] = None,
        completed_at: Optional[datetime] = None
    ):
        super().__init__(id, created_at, updated_at)
        self.title = self._validate_title(title)
        self.description = description.strip()
        self.project_id = project_id
        self.tenant_id = tenant_id
        self.created_by_id = created_by_id
        self.assigned_to_id = assigned_to_id
        self.status = status
        self.priority = priority
        self.due_date = due_date
        self.completed_at = completed_at
    
    def _validate_title(self, title: str) -> str:
        """Validate task title."""
        if not title or not title.strip():
            raise ValueError("Task title cannot be empty")
        title = title.strip()
        if len(title) < 2:
            raise ValueError("Task title must be at least 2 characters long")
        return title
    
    def update_info(
        self,
        title: Optional[str] = None,
        description: Optional[str] = None,
        priority: Optional[TaskPriority] = None,
        due_date: Optional[datetime] = None
    ) -> None:
        """Update task information."""
        if title is not None:
            self.title = self._validate_title(title)
        if description is not None:
            self.description = description.strip()
        if priority is not None:
            self.priority = priority
        if due_date is not None:
            self.due_date = due_date
        
        self.update_timestamp()
    
    def assign_to(self, user_id: UUID) -> None:
        """Assign task to a user."""
        self.assigned_to_id = user_id
        self.update_timestamp()
    
    def unassign(self) -> None:
        """Remove task assignment."""
        self.assigned_to_id = None
        self.update_timestamp()
    
    def update_status(self, status: TaskStatus) -> None:
        """Update task status."""
        old_status = self.status
        self.status = status
        
        # Set completion timestamp
        if status == TaskStatus.COMPLETED and old_status != TaskStatus.COMPLETED:
            self.completed_at = datetime.utcnow()
        elif status != TaskStatus.COMPLETED and old_status == TaskStatus.COMPLETED:
            self.completed_at = None
        
        self.update_timestamp()
    
    def start(self) -> None:
        """Start working on the task."""
        if self.status == TaskStatus.TODO:
            self.status = TaskStatus.IN_PROGRESS
            self.update_timestamp()
    
    def complete(self) -> None:
        """Mark task as completed."""
        self.update_status(TaskStatus.COMPLETED)
    
    def cancel(self) -> None:
        """Cancel the task."""
        self.update_status(TaskStatus.CANCELLED)
    
    def send_for_review(self) -> None:
        """Send task for review."""
        if self.status == TaskStatus.IN_PROGRESS:
            self.status = TaskStatus.IN_REVIEW
            self.update_timestamp()
    
    def is_overdue(self) -> bool:
        """Check if task is overdue."""
        if not self.due_date:
            return False
        return (
            self.status not in [TaskStatus.COMPLETED, TaskStatus.CANCELLED]
            and datetime.utcnow() > self.due_date
        )
    
    def is_assigned_to(self, user_id: UUID) -> bool:
        """Check if task is assigned to specific user."""
        return self.assigned_to_id == user_id
    
    def is_completed(self) -> bool:
        """Check if task is completed."""
        return self.status == TaskStatus.COMPLETED