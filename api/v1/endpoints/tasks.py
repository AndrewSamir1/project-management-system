"""Task management endpoints."""

import logging
from typing import Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

from ...dependencies.database import get_session
from ...dependencies.auth import get_current_active_user
from ...schemas.task import TaskCreate, TaskUpdate, TaskResponse, TaskListResponse
from domain.entities.user import User
from domain.entities.task import TaskStatus
from application.use_cases.task import (
    CreateTaskUseCase,
    GetTasksUseCase,
    UpdateTaskUseCase,
    DeleteTaskUseCase
)
from infrastructure.repositories.task_repository_impl import TaskRepositoryImpl
from infrastructure.repositories.project_repository_impl import ProjectRepositoryImpl
from infrastructure.repositories.user_repository_impl import UserRepositoryImpl
from domain.exceptions.auth import AuthorizationError
from domain.exceptions.business import EntityNotFoundError, ValidationError

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.post("/", response_model=TaskResponse)
async def create_task(
    task_data: TaskCreate,
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_session)
):
    """
    Create a new task.
    
    Creates a new task in the specified project.
    User must be a member of the project.
    """
    try:
        # Initialize repositories
        task_repository = TaskRepositoryImpl(session)
        project_repository = ProjectRepositoryImpl(session)
        user_repository = UserRepositoryImpl(session)
        
        # Execute use case
        use_case = CreateTaskUseCase(task_repository, project_repository, user_repository)
        task = await use_case.execute(
            title=task_data.title,
            description=task_data.description,
            project_id=task_data.project_id,
            created_by_id=current_user.id,
            tenant_id=current_user.tenant_id,
            assigned_to_id=task_data.assigned_to_id,
            priority=task_data.priority,
            due_date=task_data.due_date
        )
        
        return TaskResponse.from_orm(task)
        
    except EntityNotFoundError as e:
        logger.warning(f"Entity not found for create task: {e}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except AuthorizationError as e:
        logger.warning(f"Authorization failed for create task: {e}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    except ValidationError as e:
        logger.warning(f"Validation failed for create task: {e}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Unexpected error in create task endpoint: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/", response_model=TaskListResponse)
async def get_tasks(
    project_id: Optional[UUID] = Query(None, description="Filter by project ID"),
    assigned_to_me: bool = Query(False, description="Filter tasks assigned to current user"),
    status: Optional[TaskStatus] = Query(None, description="Filter by task status"),
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_session)
):
    """
    Get tasks accessible to the current user.
    
    Returns tasks from projects where the user is a member.
    Can be filtered by project, assignment, or status.
    """
    try:
        # Initialize repositories
        task_repository = TaskRepositoryImpl(session)
        project_repository = ProjectRepositoryImpl(session)
        
        # Execute use case
        use_case = GetTasksUseCase(task_repository, project_repository)
        tasks = await use_case.execute(
            user_id=current_user.id,
            tenant_id=current_user.tenant_id,
            project_id=project_id,
            assigned_to_me=assigned_to_me,
            status=status,
            limit=limit,
            offset=offset
        )
        
        task_responses = [TaskResponse.from_orm(task) for task in tasks]
        
        return TaskListResponse(
            tasks=task_responses,
            total=len(task_responses),  # Simplified for now
            limit=limit,
            offset=offset
        )
        
    except Exception as e:
        logger.error(f"Unexpected error in get tasks endpoint: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(
    task_id: UUID,
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_session)
):
    """Get a specific task by ID."""
    try:
        task_repository = TaskRepositoryImpl(session)
        project_repository = ProjectRepositoryImpl(session)
        
        task = await task_repository.get_by_id(task_id)
        
        if not task or task.tenant_id != current_user.tenant_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Task not found"
            )
        
        # Check if user has access to the task's project
        project = await project_repository.get_by_id(task.project_id)
        if not project or not project.is_member(current_user.id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to access this task"
            )
        
        return TaskResponse.from_orm(task)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error in get task endpoint for task {task_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: UUID,
    task_data: TaskUpdate,
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_session)
):
    """Update a task."""
    try:
        # Initialize repositories
        task_repository = TaskRepositoryImpl(session)
        project_repository = ProjectRepositoryImpl(session)
        user_repository = UserRepositoryImpl(session)
        
        # Execute use case
        use_case = UpdateTaskUseCase(task_repository, project_repository, user_repository)
        task = await use_case.execute(
            task_id=task_id,
            user_id=current_user.id,
            tenant_id=current_user.tenant_id,
            title=task_data.title,
            description=task_data.description,
            status=task_data.status,
            priority=task_data.priority,
            assigned_to_id=task_data.assigned_to_id,
            due_date=task_data.due_date
        )
        
        return TaskResponse.from_orm(task)
        
    except EntityNotFoundError as e:
        logger.warning(f"Task not found for update - task {task_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except AuthorizationError as e:
        logger.warning(f"Authorization failed for update task {task_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    except ValidationError as e:
        logger.warning(f"Validation failed for update task {task_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Unexpected error in update task endpoint for task {task_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.delete("/{task_id}")
async def delete_task(
    task_id: UUID,
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_session)
):
    """Delete a task."""
    try:
        # Initialize repositories
        task_repository = TaskRepositoryImpl(session)
        project_repository = ProjectRepositoryImpl(session)
        user_repository = UserRepositoryImpl(session)
        
        # Execute use case
        use_case = DeleteTaskUseCase(task_repository, project_repository, user_repository)
        success = await use_case.execute(
            task_id=task_id,
            user_id=current_user.id,
            tenant_id=current_user.tenant_id
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Task not found"
            )
        
        return {"message": "Task deleted successfully"}
        
    except EntityNotFoundError as e:
        logger.warning(f"Task not found for deletion - task {task_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except AuthorizationError as e:
        logger.warning(f"Authorization failed for delete task {task_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Unexpected error in delete task endpoint for task {task_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )