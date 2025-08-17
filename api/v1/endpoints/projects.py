"""Project management endpoints."""

import logging
from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

from ...dependencies.database import get_session
from ...dependencies.auth import get_current_active_user, get_tenant_id_from_token
from ...schemas.project import ProjectCreate, ProjectUpdate, ProjectResponse, ProjectListResponse
from domain.entities.user import User
from application.use_cases.project import (
    CreateProjectUseCase,
    GetProjectsUseCase,
    UpdateProjectUseCase,
    DeleteProjectUseCase
)
from infrastructure.repositories.project_repository_impl import ProjectRepositoryImpl
from infrastructure.repositories.user_repository_impl import UserRepositoryImpl
from domain.exceptions.auth import AuthorizationError
from domain.exceptions.business import EntityNotFoundError, ValidationError

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post("/", response_model=ProjectResponse)
async def create_project(
    project_data: ProjectCreate,
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_session)
):
    """
    Create a new project.
    
    Creates a new project with the current user as owner.
    Only managers and admins can create projects.
    """
    try:
        # Initialize repositories
        project_repository = ProjectRepositoryImpl(session)
        user_repository = UserRepositoryImpl(session)
        
        # Execute use case
        use_case = CreateProjectUseCase(project_repository, user_repository)
        project = await use_case.execute(
            name=project_data.name,
            description=project_data.description,
            owner_id=current_user.id,
            tenant_id=current_user.tenant_id,
            start_date=project_data.start_date,
            end_date=project_data.end_date,
            member_ids=project_data.member_ids
        )
        
        return ProjectResponse.from_orm(project)
        
    except AuthorizationError as e:
        logger.warning(f"Authorization failed for create project: {e}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    except ValidationError as e:
        logger.warning(f"Validation failed for create project: {e}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Unexpected error in create project endpoint: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/", response_model=ProjectListResponse)
async def get_projects(
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_session)
):
    """
    Get projects accessible to the current user.
    
    Returns projects where the user is either owner or member.
    """
    try:
        # Initialize repository
        project_repository = ProjectRepositoryImpl(session)
        
        # Execute use case
        use_case = GetProjectsUseCase(project_repository)
        projects = await use_case.execute(
            user_id=current_user.id,
            tenant_id=current_user.tenant_id,
            limit=limit,
            offset=offset
        )
        
        project_responses = [ProjectResponse.from_orm(project) for project in projects]
        
        return ProjectListResponse(
            projects=project_responses,
            total=len(project_responses),  # Simplified for now
            limit=limit,
            offset=offset
        )
        
    except Exception as e:
        logger.error(f"Unexpected error in get projects endpoint: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: UUID,
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_session)
):
    """Get a specific project by ID."""
    try:
        project_repository = ProjectRepositoryImpl(session)
        
        project = await project_repository.get_by_id(project_id)
        
        if not project or project.tenant_id != current_user.tenant_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found"
            )
        
        # Check if user has access to this project
        if not project.is_member(current_user.id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to access this project"
            )
        
        return ProjectResponse.from_orm(project)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error in get project endpoint for project {project_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.put("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: UUID,
    project_data: ProjectUpdate,
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_session)
):
    """Update a project."""
    try:
        # Initialize repositories
        project_repository = ProjectRepositoryImpl(session)
        user_repository = UserRepositoryImpl(session)
        
        # Execute use case
        use_case = UpdateProjectUseCase(project_repository, user_repository)
        project = await use_case.execute(
            project_id=project_id,
            user_id=current_user.id,
            tenant_id=current_user.tenant_id,
            name=project_data.name,
            description=project_data.description,
            status=project_data.status,
            start_date=project_data.start_date,
            end_date=project_data.end_date,
            member_ids=project_data.member_ids
        )
        
        return ProjectResponse.from_orm(project)
        
    except EntityNotFoundError as e:
        logger.warning(f"Project not found for update - project {project_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except AuthorizationError as e:
        logger.warning(f"Authorization failed for update project {project_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    except ValidationError as e:
        logger.warning(f"Validation failed for update project {project_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Unexpected error in update project endpoint for project {project_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.delete("/{project_id}")
async def delete_project(
    project_id: UUID,
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_session)
):
    """Delete a project."""
    try:
        # Initialize repositories
        project_repository = ProjectRepositoryImpl(session)
        user_repository = UserRepositoryImpl(session)
        
        # Execute use case
        use_case = DeleteProjectUseCase(project_repository, user_repository)
        success = await use_case.execute(
            project_id=project_id,
            user_id=current_user.id,
            tenant_id=current_user.tenant_id
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found"
            )
        
        return {"message": "Project deleted successfully"}
        
    except EntityNotFoundError as e:
        logger.warning(f"Project not found for deletion - project {project_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except AuthorizationError as e:
        logger.warning(f"Authorization failed for delete project {project_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Unexpected error in delete project endpoint for project {project_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )