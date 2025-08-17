"""Project management use cases."""

from datetime import datetime
from typing import List, Optional, Set
from uuid import UUID

from domain.entities.project import Project, ProjectStatus
from domain.entities.user import User
from domain.repositories.project_repository import ProjectRepository
from domain.repositories.user_repository import UserRepository
from domain.exceptions.auth import AuthorizationError
from domain.exceptions.business import EntityNotFoundError, ValidationError


class CreateProjectUseCase:
    """Use case for creating a new project."""
    
    def __init__(self, project_repository: ProjectRepository, user_repository: UserRepository):
        self.project_repository = project_repository
        self.user_repository = user_repository
    
    async def execute(
        self,
        name: str,
        description: str,
        owner_id: UUID,
        tenant_id: UUID,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        member_ids: Optional[Set[UUID]] = None
    ) -> Project:
        """
        Create a new project.
        
        Args:
            name: Project name
            description: Project description
            owner_id: ID of the project owner
            tenant_id: ID of the tenant
            start_date: Project start date
            end_date: Project end date
            member_ids: Set of member user IDs
            
        Returns:
            Created project
            
        Raises:
            EntityNotFoundError: If owner doesn't exist
            AuthorizationError: If owner can't create projects
            ValidationError: If validation fails
        """
        # Verify owner exists and can create projects
        owner = await self.user_repository.get_by_id(owner_id)
        if not owner:
            raise EntityNotFoundError("Owner not found")
        
        if owner.tenant_id != tenant_id:
            raise AuthorizationError("Owner not in the same tenant")
        
        if not owner.can_manage_projects():
            raise AuthorizationError("User is not authorized to create projects")
        
        # Validate member IDs belong to the same tenant
        if member_ids:
            for member_id in member_ids:
                member = await self.user_repository.get_by_id(member_id)
                if not member or member.tenant_id != tenant_id:
                    raise ValidationError(f"Invalid member ID: {member_id}")
        
        project = Project(
            name=name,
            description=description,
            tenant_id=tenant_id,
            owner_id=owner_id,
            start_date=start_date,
            end_date=end_date,
            member_ids=member_ids or set()
        )
        
        return await self.project_repository.create(project)


class GetProjectsUseCase:
    """Use case for retrieving projects."""
    
    def __init__(self, project_repository: ProjectRepository):
        self.project_repository = project_repository
    
    async def execute(
        self,
        user_id: UUID,
        tenant_id: UUID,
        limit: int = 100,
        offset: int = 0
    ) -> List[Project]:
        """
        Get projects accessible to the user.
        
        Args:
            user_id: ID of the requesting user
            tenant_id: ID of the tenant
            limit: Maximum number of projects to return
            offset: Number of projects to skip
            
        Returns:
            List of projects
        """
        # Get projects where user is owner or member
        owned_projects = await self.project_repository.get_by_owner(
            owner_id=user_id,
            tenant_id=tenant_id,
            limit=limit,
            offset=offset
        )
        
        member_projects = await self.project_repository.get_by_member(
            member_id=user_id,
            tenant_id=tenant_id,
            limit=limit,
            offset=offset
        )
        
        # Combine and deduplicate
        all_projects = {p.id: p for p in owned_projects + member_projects}
        return list(all_projects.values())[:limit]


class UpdateProjectUseCase:
    """Use case for updating a project."""
    
    def __init__(self, project_repository: ProjectRepository, user_repository: UserRepository):
        self.project_repository = project_repository
        self.user_repository = user_repository
    
    async def execute(
        self,
        project_id: UUID,
        user_id: UUID,
        tenant_id: UUID,
        name: Optional[str] = None,
        description: Optional[str] = None,
        status: Optional[ProjectStatus] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        member_ids: Optional[Set[UUID]] = None
    ) -> Project:
        """
        Update a project.
        
        Args:
            project_id: ID of the project to update
            user_id: ID of the requesting user
            tenant_id: ID of the tenant
            name: New project name
            description: New project description
            status: New project status
            start_date: New start date
            end_date: New end date
            member_ids: New set of member IDs
            
        Returns:
            Updated project
            
        Raises:
            EntityNotFoundError: If project doesn't exist
            AuthorizationError: If user can't update the project
        """
        project = await self.project_repository.get_by_id(project_id)
        if not project or project.tenant_id != tenant_id:
            raise EntityNotFoundError("Project not found")
        
        # Check authorization (owner or admin/manager)
        user = await self.user_repository.get_by_id(user_id)
        if not user:
            raise EntityNotFoundError("User not found")
        
        can_update = (
            project.owner_id == user_id or
            user.can_manage_projects()
        )
        
        if not can_update:
            raise AuthorizationError("Not authorized to update this project")
        
        # Update project fields
        if name is not None or description is not None or start_date is not None or end_date is not None:
            project.update_info(name, description, start_date, end_date)
        
        if status is not None:
            project.update_status(status)
        
        if member_ids is not None:
            # Validate member IDs belong to the same tenant
            for member_id in member_ids:
                member = await self.user_repository.get_by_id(member_id)
                if not member or member.tenant_id != tenant_id:
                    raise ValidationError(f"Invalid member ID: {member_id}")
            
            project.member_ids = member_ids
            project.update_timestamp()
        
        return await self.project_repository.update(project)


class DeleteProjectUseCase:
    """Use case for deleting a project."""
    
    def __init__(self, project_repository: ProjectRepository, user_repository: UserRepository):
        self.project_repository = project_repository
        self.user_repository = user_repository
    
    async def execute(self, project_id: UUID, user_id: UUID, tenant_id: UUID) -> bool:
        """
        Delete a project.
        
        Args:
            project_id: ID of the project to delete
            user_id: ID of the requesting user
            tenant_id: ID of the tenant
            
        Returns:
            True if project was deleted
            
        Raises:
            EntityNotFoundError: If project doesn't exist
            AuthorizationError: If user can't delete the project
        """
        project = await self.project_repository.get_by_id(project_id)
        if not project or project.tenant_id != tenant_id:
            raise EntityNotFoundError("Project not found")
        
        # Check authorization (owner or admin)
        user = await self.user_repository.get_by_id(user_id)
        if not user:
            raise EntityNotFoundError("User not found")
        
        can_delete = (
            project.owner_id == user_id or
            user.is_admin()
        )
        
        if not can_delete:
            raise AuthorizationError("Not authorized to delete this project")
        
        return await self.project_repository.delete(project_id)