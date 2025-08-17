"""Task management use cases."""

from datetime import datetime
from typing import List, Optional
from uuid import UUID

from domain.entities.task import Task, TaskStatus, TaskPriority
from domain.repositories.task_repository import TaskRepository
from domain.repositories.project_repository import ProjectRepository
from domain.repositories.user_repository import UserRepository
from domain.exceptions.auth import AuthorizationError
from domain.exceptions.business import EntityNotFoundError, ValidationError


class CreateTaskUseCase:
    """Use case for creating a new task."""
    
    def __init__(
        self,
        task_repository: TaskRepository,
        project_repository: ProjectRepository,
        user_repository: UserRepository
    ):
        self.task_repository = task_repository
        self.project_repository = project_repository
        self.user_repository = user_repository
    
    async def execute(
        self,
        title: str,
        description: str,
        project_id: UUID,
        created_by_id: UUID,
        tenant_id: UUID,
        assigned_to_id: Optional[UUID] = None,
        priority: TaskPriority = TaskPriority.MEDIUM,
        due_date: Optional[datetime] = None
    ) -> Task:
        """
        Create a new task.
        
        Args:
            title: Task title
            description: Task description
            project_id: ID of the project
            created_by_id: ID of the user creating the task
            tenant_id: ID of the tenant
            assigned_to_id: ID of the assignee (optional)
            priority: Task priority
            due_date: Task due date (optional)
            
        Returns:
            Created task
            
        Raises:
            EntityNotFoundError: If project or user doesn't exist
            AuthorizationError: If user can't create tasks in the project
        """
        # Verify project exists and user has access
        project = await self.project_repository.get_by_id(project_id)
        if not project or project.tenant_id != tenant_id:
            raise EntityNotFoundError("Project not found")
        
        creator = await self.user_repository.get_by_id(created_by_id)
        if not creator or creator.tenant_id != tenant_id:
            raise EntityNotFoundError("Creator not found")
        
        # Check if user can create tasks in this project
        if not project.is_member(created_by_id):
            raise AuthorizationError("Not authorized to create tasks in this project")
        
        # Validate assignee if provided
        if assigned_to_id:
            assignee = await self.user_repository.get_by_id(assigned_to_id)
            if not assignee or assignee.tenant_id != tenant_id:
                raise ValidationError("Invalid assignee")
            
            if not project.is_member(assigned_to_id):
                raise ValidationError("Assignee is not a member of the project")
        
        task = Task(
            title=title,
            description=description,
            project_id=project_id,
            tenant_id=tenant_id,
            created_by_id=created_by_id,
            assigned_to_id=assigned_to_id,
            priority=priority,
            due_date=due_date
        )
        
        return await self.task_repository.create(task)


class GetTasksUseCase:
    """Use case for retrieving tasks."""
    
    def __init__(
        self,
        task_repository: TaskRepository,
        project_repository: ProjectRepository
    ):
        self.task_repository = task_repository
        self.project_repository = project_repository
    
    async def execute(
        self,
        user_id: UUID,
        tenant_id: UUID,
        project_id: Optional[UUID] = None,
        assigned_to_me: bool = False,
        status: Optional[TaskStatus] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Task]:
        """
        Get tasks accessible to the user.
        
        Args:
            user_id: ID of the requesting user
            tenant_id: ID of the tenant
            project_id: Filter by project ID (optional)
            assigned_to_me: Filter tasks assigned to the user
            status: Filter by task status (optional)
            limit: Maximum number of tasks to return
            offset: Number of tasks to skip
            
        Returns:
            List of tasks
        """
        if project_id:
            # Verify user has access to the project
            project = await self.project_repository.get_by_id(project_id)
            if not project or project.tenant_id != tenant_id:
                return []
            
            if not project.is_member(user_id):
                return []
            
            return await self.task_repository.get_by_project(
                project_id=project_id,
                tenant_id=tenant_id,
                limit=limit,
                offset=offset
            )
        
        if assigned_to_me:
            return await self.task_repository.get_by_assignee(
                assignee_id=user_id,
                tenant_id=tenant_id,
                limit=limit,
                offset=offset
            )
        
        if status:
            return await self.task_repository.get_by_status(
                status=status,
                tenant_id=tenant_id,
                limit=limit,
                offset=offset
            )
        
        # Get all tasks from accessible projects
        # This is a simplified implementation - in practice, you might want to optimize this
        user_projects = await self.project_repository.get_by_member(
            member_id=user_id,
            tenant_id=tenant_id
        )
        
        owned_projects = await self.project_repository.get_by_owner(
            owner_id=user_id,
            tenant_id=tenant_id
        )
        
        all_projects = {p.id: p for p in user_projects + owned_projects}
        all_tasks = []
        
        for project_id in all_projects.keys():
            project_tasks = await self.task_repository.get_by_project(
                project_id=project_id,
                tenant_id=tenant_id,
                limit=limit,
                offset=0
            )
            all_tasks.extend(project_tasks)
        
        return all_tasks[offset:offset + limit]


class UpdateTaskUseCase:
    """Use case for updating a task."""
    
    def __init__(
        self,
        task_repository: TaskRepository,
        project_repository: ProjectRepository,
        user_repository: UserRepository
    ):
        self.task_repository = task_repository
        self.project_repository = project_repository
        self.user_repository = user_repository
    
    async def execute(
        self,
        task_id: UUID,
        user_id: UUID,
        tenant_id: UUID,
        title: Optional[str] = None,
        description: Optional[str] = None,
        status: Optional[TaskStatus] = None,
        priority: Optional[TaskPriority] = None,
        assigned_to_id: Optional[UUID] = None,
        due_date: Optional[datetime] = None
    ) -> Task:
        """
        Update a task.
        
        Args:
            task_id: ID of the task to update
            user_id: ID of the requesting user
            tenant_id: ID of the tenant
            title: New task title
            description: New task description
            status: New task status
            priority: New task priority
            assigned_to_id: New assignee ID
            due_date: New due date
            
        Returns:
            Updated task
            
        Raises:
            EntityNotFoundError: If task doesn't exist
            AuthorizationError: If user can't update the task
        """
        task = await self.task_repository.get_by_id(task_id)
        if not task or task.tenant_id != tenant_id:
            raise EntityNotFoundError("Task not found")
        
        # Verify project access
        project = await self.project_repository.get_by_id(task.project_id)
        if not project or not project.is_member(user_id):
            raise AuthorizationError("Not authorized to update this task")
        
        # Validate assignee if provided
        if assigned_to_id:
            assignee = await self.user_repository.get_by_id(assigned_to_id)
            if not assignee or assignee.tenant_id != tenant_id:
                raise ValidationError("Invalid assignee")
            
            if not project.is_member(assigned_to_id):
                raise ValidationError("Assignee is not a member of the project")
        
        # Update task fields
        if title is not None or description is not None or priority is not None or due_date is not None:
            task.update_info(title, description, priority, due_date)
        
        if status is not None:
            task.update_status(status)
        
        if assigned_to_id is not None:
            if assigned_to_id:
                task.assign_to(assigned_to_id)
            else:
                task.unassign()
        
        return await self.task_repository.update(task)


class DeleteTaskUseCase:
    """Use case for deleting a task."""
    
    def __init__(
        self,
        task_repository: TaskRepository,
        project_repository: ProjectRepository,
        user_repository: UserRepository
    ):
        self.task_repository = task_repository
        self.project_repository = project_repository
        self.user_repository = user_repository
    
    async def execute(self, task_id: UUID, user_id: UUID, tenant_id: UUID) -> bool:
        """
        Delete a task.
        
        Args:
            task_id: ID of the task to delete
            user_id: ID of the requesting user
            tenant_id: ID of the tenant
            
        Returns:
            True if task was deleted
            
        Raises:
            EntityNotFoundError: If task doesn't exist
            AuthorizationError: If user can't delete the task
        """
        task = await self.task_repository.get_by_id(task_id)
        if not task or task.tenant_id != tenant_id:
            raise EntityNotFoundError("Task not found")
        
        # Verify project access and permissions
        project = await self.project_repository.get_by_id(task.project_id)
        if not project:
            raise EntityNotFoundError("Project not found")
        
        user = await self.user_repository.get_by_id(user_id)
        if not user:
            raise EntityNotFoundError("User not found")
        
        # Can delete if: task creator, project owner, or admin/manager
        can_delete = (
            task.created_by_id == user_id or
            project.owner_id == user_id or
            user.can_manage_projects()
        )
        
        if not can_delete:
            raise AuthorizationError("Not authorized to delete this task")
        
        return await self.task_repository.delete(task_id)