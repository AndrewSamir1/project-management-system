"""Unit tests for application use cases."""

import pytest
from datetime import datetime, timedelta
from typing import Set
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

from application.use_cases.auth import LoginUseCase, RegisterUseCase
from application.use_cases.project import (
    CreateProjectUseCase,
    GetProjectsUseCase,
    UpdateProjectUseCase,
    DeleteProjectUseCase
)
from application.use_cases.task import (
    CreateTaskUseCase,
    GetTasksUseCase,
    UpdateTaskUseCase,
    DeleteTaskUseCase
)
from domain.entities.user import User, UserRole
from domain.entities.tenant import Tenant
from domain.entities.project import Project, ProjectStatus
from domain.entities.task import Task, TaskStatus, TaskPriority
from domain.exceptions.auth import AuthenticationError, AuthorizationError
from domain.exceptions.business import DuplicateEntityError, EntityNotFoundError, ValidationError


class TestLoginUseCase:
    """Test cases for LoginUseCase."""
    
    @pytest.fixture
    def mock_user_repository(self):
        return AsyncMock()
    
    @pytest.fixture
    def mock_password_service(self):
        return Mock()
    
    @pytest.fixture
    def mock_token_service(self):
        return Mock()
    
    @pytest.fixture
    def use_case(self, mock_user_repository, mock_password_service, mock_token_service):
        return LoginUseCase(
            user_repository=mock_user_repository,
            password_service=mock_password_service,
            token_service=mock_token_service
        )
    
    @pytest.mark.asyncio
    async def test_successful_login(self, use_case, mock_user_repository, mock_password_service, mock_token_service):
        """Test successful user login."""
        # Setup
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="hashed_password",
            tenant_id=uuid4(),
            role=UserRole.MEMBER
        )
        mock_user_repository.get_by_email.return_value = user
        mock_password_service.verify_password.return_value = True
        mock_token_service.create_access_token.return_value = "test_token"
        
        # Execute
        result = await use_case.execute("test@example.com", "password123")
        
        # Assert
        assert result["access_token"] == "test_token"
        assert result["token_type"] == "bearer"
        assert result["user"]["email"] == user.email
        assert result["user"]["username"] == user.username
        assert result["user"]["role"] == user.role.value
        
        mock_user_repository.get_by_email.assert_called_once_with("test@example.com")
        mock_password_service.verify_password.assert_called_once_with("password123", "hashed_password")
        mock_token_service.create_access_token.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_login_with_empty_credentials(self, use_case):
        """Test login with empty email or password."""
        with pytest.raises(AuthenticationError, match="Email and password are required"):
            await use_case.execute("", "password")
        
        with pytest.raises(AuthenticationError, match="Email and password are required"):
            await use_case.execute("test@example.com", "")
    
    @pytest.mark.asyncio
    async def test_login_with_invalid_email(self, use_case, mock_user_repository):
        """Test login with non-existent email."""
        mock_user_repository.get_by_email.return_value = None
        
        with pytest.raises(AuthenticationError, match="Invalid email or password"):
            await use_case.execute("invalid@example.com", "password123")
    
    @pytest.mark.asyncio
    async def test_login_with_invalid_password(self, use_case, mock_user_repository, mock_password_service):
        """Test login with incorrect password."""
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="hashed_password",
            tenant_id=uuid4()
        )
        mock_user_repository.get_by_email.return_value = user
        mock_password_service.verify_password.return_value = False
        
        with pytest.raises(AuthenticationError, match="Invalid email or password"):
            await use_case.execute("test@example.com", "wrong_password")
    
    @pytest.mark.asyncio
    async def test_login_with_inactive_user(self, use_case, mock_user_repository, mock_password_service):
        """Test login with inactive user account."""
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="hashed_password",
            tenant_id=uuid4(),
            is_active=False
        )
        mock_user_repository.get_by_email.return_value = user
        mock_password_service.verify_password.return_value = True
        
        with pytest.raises(AuthenticationError, match="Account is deactivated"):
            await use_case.execute("test@example.com", "password123")


class TestRegisterUseCase:
    """Test cases for RegisterUseCase."""
    
    @pytest.fixture
    def mock_user_repository(self):
        return AsyncMock()
    
    @pytest.fixture
    def mock_tenant_repository(self):
        return AsyncMock()
    
    @pytest.fixture
    def mock_password_service(self):
        return Mock()
    
    @pytest.fixture
    def mock_token_service(self):
        return Mock()
    
    @pytest.fixture
    def use_case(self, mock_user_repository, mock_tenant_repository, mock_password_service, mock_token_service):
        return RegisterUseCase(
            user_repository=mock_user_repository,
            tenant_repository=mock_tenant_repository,
            password_service=mock_password_service,
            token_service=mock_token_service
        )
    
    @pytest.mark.asyncio
    async def test_successful_registration_with_new_tenant(
        self, use_case, mock_user_repository, mock_tenant_repository, mock_password_service, mock_token_service
    ):
        """Test successful user registration with new tenant creation."""
        # Setup
        mock_user_repository.exists_by_email.return_value = False
        mock_user_repository.exists_by_username.return_value = False
        mock_user_repository.get_by_tenant.return_value = []  # No existing users
        mock_tenant_repository.get_by_domain.return_value = None
        
        tenant = Tenant(name="Test Company", domain="test-company")
        mock_tenant_repository.create.return_value = tenant
        
        user = User(
            email="admin@test.com",
            username="admin",
            hashed_password="hashed_password",
            tenant_id=tenant.id,
            role=UserRole.ADMIN
        )
        mock_user_repository.create.return_value = user
        
        mock_password_service.hash_password.return_value = "hashed_password"
        mock_token_service.create_access_token.return_value = "test_token"
        
        # Execute
        result = await use_case.execute(
            email="admin@test.com",
            username="admin",
            password="password123",
            first_name="Admin",
            last_name="User",
            tenant_name="Test Company",
            tenant_domain="test-company"
        )
        
        # Assert
        assert result["access_token"] == "test_token"
        assert result["user"]["email"] == "admin@test.com"
        assert result["user"]["role"] == UserRole.ADMIN.value
        
        mock_tenant_repository.create.assert_called_once()
        mock_user_repository.create.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_registration_with_empty_fields(self, use_case):
        """Test registration with empty required fields."""
        with pytest.raises(ValidationError, match="Email, username, and password are required"):
            await use_case.execute("", "username", "password")
        
        with pytest.raises(ValidationError, match="Email, username, and password are required"):
            await use_case.execute("email@test.com", "", "password")
    
    @pytest.mark.asyncio
    async def test_registration_with_short_password(self, use_case):
        """Test registration with password too short."""
        with pytest.raises(ValidationError, match="Password must be at least 8 characters long"):
            await use_case.execute("test@example.com", "testuser", "short")
    
    @pytest.mark.asyncio
    async def test_registration_with_duplicate_email(self, use_case, mock_user_repository):
        """Test registration with already existing email."""
        mock_user_repository.exists_by_email.return_value = True
        
        with pytest.raises(DuplicateEntityError, match="User with this email already exists"):
            await use_case.execute("existing@example.com", "newuser", "password123")
    
    @pytest.mark.asyncio
    async def test_registration_with_duplicate_username(self, use_case, mock_user_repository):
        """Test registration with already existing username."""
        mock_user_repository.exists_by_email.return_value = False
        mock_user_repository.exists_by_username.return_value = True
        
        with pytest.raises(DuplicateEntityError, match="User with this username already exists"):
            await use_case.execute("new@example.com", "existinguser", "password123")
    
    @pytest.mark.asyncio
    async def test_registration_with_duplicate_tenant_domain(
        self, use_case, mock_user_repository, mock_tenant_repository
    ):
        """Test registration with already existing tenant domain."""
        mock_user_repository.exists_by_email.return_value = False
        mock_user_repository.exists_by_username.return_value = False
        mock_tenant_repository.get_by_domain.return_value = Tenant(name="Existing", domain="existing-domain")
        
        with pytest.raises(DuplicateEntityError, match="Tenant with this domain already exists"):
            await use_case.execute(
                email="new@example.com",
                username="newuser",
                password="password123",
                tenant_name="New Company",
                tenant_domain="existing-domain"
            )
    
    @pytest.mark.asyncio
    async def test_registration_as_member_when_users_exist(
        self, use_case, mock_user_repository, mock_tenant_repository, mock_password_service, mock_token_service
    ):
        """Test that new users become members when other users exist in tenant."""
        # Setup
        tenant_id = uuid4()
        mock_user_repository.exists_by_email.return_value = False
        mock_user_repository.exists_by_username.return_value = False
        mock_user_repository.get_by_tenant.return_value = [User(
            email="existing@test.com",
            username="existing",
            hashed_password="hash",
            tenant_id=tenant_id
        )]  # Existing user in tenant
        
        tenant = Tenant(name="Test Company", domain="test-company", id=tenant_id)
        mock_tenant_repository.get_by_domain.return_value = None  # No existing tenant with this domain
        mock_tenant_repository.create.return_value = tenant
        
        user = User(
            email="member@test.com",
            username="member",
            hashed_password="hashed_password",
            tenant_id=tenant_id,
            role=UserRole.MEMBER  # Should be member, not admin
        )
        mock_user_repository.create.return_value = user
        
        mock_password_service.hash_password.return_value = "hashed_password"
        mock_token_service.create_access_token.return_value = "test_token"
        
        # Execute
        result = await use_case.execute(
            email="member@test.com",
            username="member",
            password="password123",
            tenant_name="Test Company",
            tenant_domain="test-company"
        )
        
        # Assert
        assert result["user"]["role"] == UserRole.MEMBER.value


class TestCreateProjectUseCase:
    """Test cases for CreateProjectUseCase."""
    
    @pytest.fixture
    def mock_project_repository(self):
        return AsyncMock()
    
    @pytest.fixture
    def mock_user_repository(self):
        return AsyncMock()
    
    @pytest.fixture
    def use_case(self, mock_project_repository, mock_user_repository):
        return CreateProjectUseCase(
            project_repository=mock_project_repository,
            user_repository=mock_user_repository
        )
    
    @pytest.mark.asyncio
    async def test_successful_project_creation(
        self, use_case, mock_project_repository, mock_user_repository
    ):
        """Test successful project creation."""
        # Setup
        tenant_id = uuid4()
        owner_id = uuid4()
        owner = User(
            email="owner@test.com",
            username="owner",
            hashed_password="hash",
            tenant_id=tenant_id,
            role=UserRole.ADMIN
        )
        owner.id = owner_id
        mock_user_repository.get_by_id.return_value = owner
        
        project = Project(
            name="Test Project",
            description="Test Description",
            tenant_id=tenant_id,
            owner_id=owner_id
        )
        mock_project_repository.create.return_value = project
        
        # Execute
        result = await use_case.execute(
            name="Test Project",
            description="Test Description",
            owner_id=owner_id,
            tenant_id=tenant_id
        )
        
        # Assert
        assert result.name == "Test Project"
        assert result.description == "Test Description"
        assert result.owner_id == owner_id
        assert result.tenant_id == tenant_id
        
        mock_user_repository.get_by_id.assert_called_once_with(owner_id)
        mock_project_repository.create.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_project_creation_with_members(
        self, use_case, mock_project_repository, mock_user_repository
    ):
        """Test project creation with initial members."""
        # Setup
        tenant_id = uuid4()
        owner_id = uuid4()
        member_ids = {uuid4(), uuid4()}
        
        owner = User(
            email="owner@test.com",
            username="owner",
            hashed_password="hash",
            tenant_id=tenant_id,
            role=UserRole.ADMIN
        )
        owner.id = owner_id
        
        members = []
        for member_id in member_ids:
            member = User(
                email=f"member{member_id}@test.com",
                username=f"member{member_id}",
                hashed_password="hash",
                tenant_id=tenant_id
            )
            member.id = member_id
            members.append(member)
        
        mock_user_repository.get_by_id.side_effect = [owner] + members
        
        project = Project(
            name="Test Project",
            description="Test Description",
            tenant_id=tenant_id,
            owner_id=owner_id,
            member_ids=member_ids
        )
        mock_project_repository.create.return_value = project
        
        # Execute
        result = await use_case.execute(
            name="Test Project",
            description="Test Description",
            owner_id=owner_id,
            tenant_id=tenant_id,
            member_ids=member_ids
        )
        
        # Assert
        assert result.member_ids == member_ids
        assert mock_user_repository.get_by_id.call_count == 3  # owner + 2 members
    
    @pytest.mark.asyncio
    async def test_project_creation_with_nonexistent_owner(
        self, use_case, mock_user_repository
    ):
        """Test project creation with non-existent owner."""
        mock_user_repository.get_by_id.return_value = None
        
        with pytest.raises(EntityNotFoundError, match="Owner not found"):
            await use_case.execute(
                name="Test Project",
                description="Test Description",
                owner_id=uuid4(),
                tenant_id=uuid4()
            )
    
    @pytest.mark.asyncio
    async def test_project_creation_with_owner_from_different_tenant(
        self, use_case, mock_user_repository
    ):
        """Test project creation with owner from different tenant."""
        owner = User(
            email="owner@test.com",
            username="owner",
            hashed_password="hash",
            tenant_id=uuid4()
        )
        mock_user_repository.get_by_id.return_value = owner
        
        with pytest.raises(AuthorizationError, match="Owner not in the same tenant"):
            await use_case.execute(
                name="Test Project",
                description="Test Description",
                owner_id=owner.id,
                tenant_id=uuid4()  # Different tenant
            )
    
    @pytest.mark.asyncio
    async def test_project_creation_by_member_role(
        self, use_case, mock_user_repository
    ):
        """Test that members cannot create projects."""
        tenant_id = uuid4()
        owner = User(
            email="member@test.com",
            username="member",
            hashed_password="hash",
            tenant_id=tenant_id,
            role=UserRole.MEMBER
        )
        mock_user_repository.get_by_id.return_value = owner
        
        with pytest.raises(AuthorizationError, match="User is not authorized to create projects"):
            await use_case.execute(
                name="Test Project",
                description="Test Description",
                owner_id=owner.id,
                tenant_id=tenant_id
            )
    
    @pytest.mark.asyncio
    async def test_project_creation_with_invalid_member(
        self, use_case, mock_user_repository
    ):
        """Test project creation with invalid member ID."""
        tenant_id = uuid4()
        owner_id = uuid4()
        invalid_member_id = uuid4()
        
        owner = User(
            email="owner@test.com",
            username="owner",
            hashed_password="hash",
            tenant_id=tenant_id,
            role=UserRole.ADMIN
        )
        owner.id = owner_id
        
        mock_user_repository.get_by_id.side_effect = [owner, None]  # Owner exists, member doesn't
        
        with pytest.raises(ValidationError, match=f"Invalid member ID: {invalid_member_id}"):
            await use_case.execute(
                name="Test Project",
                description="Test Description",
                owner_id=owner_id,
                tenant_id=tenant_id,
                member_ids={invalid_member_id}
            )


class TestGetProjectsUseCase:
    """Test cases for GetProjectsUseCase."""
    
    @pytest.fixture
    def mock_project_repository(self):
        return AsyncMock()
    
    @pytest.fixture
    def use_case(self, mock_project_repository):
        return GetProjectsUseCase(project_repository=mock_project_repository)
    
    @pytest.mark.asyncio
    async def test_get_projects_for_user(self, use_case, mock_project_repository):
        """Test getting projects where user is owner or member."""
        # Setup
        user_id = uuid4()
        tenant_id = uuid4()
        
        owned_projects = [
            Project(name="Owned 1", description="", tenant_id=tenant_id, owner_id=user_id),
            Project(name="Owned 2", description="", tenant_id=tenant_id, owner_id=user_id)
        ]
        
        member_projects = [
            Project(name="Member 1", description="", tenant_id=tenant_id, owner_id=uuid4(), member_ids={user_id}),
            Project(name="Member 2", description="", tenant_id=tenant_id, owner_id=uuid4(), member_ids={user_id})
        ]
        
        mock_project_repository.get_by_owner.return_value = owned_projects
        mock_project_repository.get_by_member.return_value = member_projects
        
        # Execute
        result = await use_case.execute(user_id=user_id, tenant_id=tenant_id)
        
        # Assert
        assert len(result) == 4
        project_names = {p.name for p in result}
        assert project_names == {"Owned 1", "Owned 2", "Member 1", "Member 2"}
    
    @pytest.mark.asyncio
    async def test_get_projects_with_duplicates_removed(self, use_case, mock_project_repository):
        """Test that duplicate projects (owner and member) are deduplicated."""
        # Setup
        user_id = uuid4()
        tenant_id = uuid4()
        project_id = uuid4()
        
        # Same project where user is both owner and member
        project = Project(
            name="Test Project",
            description="",
            tenant_id=tenant_id,
            owner_id=user_id,
            member_ids={user_id}
        )
        project.id = project_id
        
        mock_project_repository.get_by_owner.return_value = [project]
        mock_project_repository.get_by_member.return_value = [project]
        
        # Execute
        result = await use_case.execute(user_id=user_id, tenant_id=tenant_id)
        
        # Assert
        assert len(result) == 1
        assert result[0].id == project_id
    
    @pytest.mark.asyncio
    async def test_get_projects_with_pagination(self, use_case, mock_project_repository):
        """Test getting projects with pagination."""
        # Setup
        user_id = uuid4()
        tenant_id = uuid4()
        
        # Create 5 projects
        projects = []
        for i in range(5):
            p = Project(
                name=f"Project {i}",
                description="",
                tenant_id=tenant_id,
                owner_id=user_id
            )
            p.id = uuid4()
            projects.append(p)
        
        mock_project_repository.get_by_owner.return_value = projects
        mock_project_repository.get_by_member.return_value = []
        
        # Execute with limit
        result = await use_case.execute(user_id=user_id, tenant_id=tenant_id, limit=3)
        
        # Assert
        assert len(result) == 3
    
    @pytest.mark.asyncio
    async def test_get_projects_empty_result(self, use_case, mock_project_repository):
        """Test getting projects when user has none."""
        mock_project_repository.get_by_owner.return_value = []
        mock_project_repository.get_by_member.return_value = []
        
        result = await use_case.execute(user_id=uuid4(), tenant_id=uuid4())
        
        assert result == []


class TestUpdateProjectUseCase:
    """Test cases for UpdateProjectUseCase."""
    
    @pytest.fixture
    def mock_project_repository(self):
        return AsyncMock()
    
    @pytest.fixture
    def mock_user_repository(self):
        return AsyncMock()
    
    @pytest.fixture
    def use_case(self, mock_project_repository, mock_user_repository):
        return UpdateProjectUseCase(
            project_repository=mock_project_repository,
            user_repository=mock_user_repository
        )
    
    @pytest.mark.asyncio
    async def test_successful_update_by_owner(
        self, use_case, mock_project_repository, mock_user_repository
    ):
        """Test successful project update by owner."""
        # Setup
        tenant_id = uuid4()
        project_id = uuid4()
        owner_id = uuid4()
        
        project = Project(
            name="Old Name",
            description="Old Description",
            tenant_id=tenant_id,
            owner_id=owner_id
        )
        project.id = project_id
        
        owner = User(
            email="owner@test.com",
            username="owner",
            hashed_password="hash",
            tenant_id=tenant_id,
            role=UserRole.MEMBER
        )
        owner.id = owner_id
        
        mock_project_repository.get_by_id.return_value = project
        mock_user_repository.get_by_id.return_value = owner
        mock_project_repository.update.return_value = project
        
        # Execute
        result = await use_case.execute(
            project_id=project_id,
            user_id=owner_id,
            tenant_id=tenant_id,
            name="New Name",
            description="New Description"
        )
        
        # Assert
        mock_project_repository.update.assert_called_once()
        # The project.update_info method should have been called
    
    @pytest.mark.asyncio
    async def test_successful_update_by_admin(
        self, use_case, mock_project_repository, mock_user_repository
    ):
        """Test successful project update by admin who is not owner."""
        # Setup
        tenant_id = uuid4()
        project_id = uuid4()
        admin_id = uuid4()
        
        project = Project(
            name="Project",
            description="Description",
            tenant_id=tenant_id,
            owner_id=uuid4()  # Different owner
        )
        project.id = project_id
        
        admin = User(
            email="admin@test.com",
            username="admin",
            hashed_password="hash",
            tenant_id=tenant_id,
            role=UserRole.ADMIN
        )
        admin.id = admin_id
        
        mock_project_repository.get_by_id.return_value = project
        mock_user_repository.get_by_id.return_value = admin
        mock_project_repository.update.return_value = project
        
        # Execute
        result = await use_case.execute(
            project_id=project_id,
            user_id=admin_id,
            tenant_id=tenant_id,
            status=ProjectStatus.COMPLETED
        )
        
        # Assert
        mock_project_repository.update.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_update_nonexistent_project(
        self, use_case, mock_project_repository
    ):
        """Test updating non-existent project."""
        mock_project_repository.get_by_id.return_value = None
        
        with pytest.raises(EntityNotFoundError, match="Project not found"):
            await use_case.execute(
                project_id=uuid4(),
                user_id=uuid4(),
                tenant_id=uuid4(),
                name="New Name"
            )
    
    @pytest.mark.asyncio
    async def test_update_project_by_non_authorized_user(
        self, use_case, mock_project_repository, mock_user_repository
    ):
        """Test that regular members who are not owners cannot update projects."""
        # Setup
        tenant_id = uuid4()
        project = Project(
            name="Project",
            description="Description",
            tenant_id=tenant_id,
            owner_id=uuid4()
        )
        
        member = User(
            email="member@test.com",
            username="member",
            hashed_password="hash",
            tenant_id=tenant_id,
            role=UserRole.MEMBER
        )
        
        mock_project_repository.get_by_id.return_value = project
        mock_user_repository.get_by_id.return_value = member
        
        with pytest.raises(AuthorizationError, match="Not authorized to update this project"):
            await use_case.execute(
                project_id=project.id,
                user_id=member.id,
                tenant_id=tenant_id,
                name="New Name"
            )
    
    @pytest.mark.asyncio
    async def test_update_project_members_with_invalid_member(
        self, use_case, mock_project_repository, mock_user_repository
    ):
        """Test updating project members with invalid member ID."""
        # Setup
        tenant_id = uuid4()
        project_id = uuid4()
        owner_id = uuid4()
        invalid_member_id = uuid4()
        
        project = Project(
            name="Project",
            description="Description",
            tenant_id=tenant_id,
            owner_id=owner_id
        )
        project.id = project_id
        
        owner = User(
            email="owner@test.com",
            username="owner",
            hashed_password="hash",
            tenant_id=tenant_id
        )
        owner.id = owner_id
        
        mock_project_repository.get_by_id.return_value = project
        mock_user_repository.get_by_id.side_effect = [owner, None]  # Owner exists, member doesn't
        
        with pytest.raises(ValidationError, match=f"Invalid member ID: {invalid_member_id}"):
            await use_case.execute(
                project_id=project_id,
                user_id=owner_id,
                tenant_id=tenant_id,
                member_ids={invalid_member_id}
            )


class TestDeleteProjectUseCase:
    """Test cases for DeleteProjectUseCase."""
    
    @pytest.fixture
    def mock_project_repository(self):
        return AsyncMock()
    
    @pytest.fixture
    def mock_user_repository(self):
        return AsyncMock()
    
    @pytest.fixture
    def use_case(self, mock_project_repository, mock_user_repository):
        return DeleteProjectUseCase(
            project_repository=mock_project_repository,
            user_repository=mock_user_repository
        )
    
    @pytest.mark.asyncio
    async def test_successful_delete_by_owner(
        self, use_case, mock_project_repository, mock_user_repository
    ):
        """Test successful project deletion by owner."""
        # Setup
        tenant_id = uuid4()
        project_id = uuid4()
        owner_id = uuid4()
        
        project = Project(
            name="Project",
            description="Description",
            tenant_id=tenant_id,
            owner_id=owner_id
        )
        project.id = project_id
        
        owner = User(
            email="owner@test.com",
            username="owner",
            hashed_password="hash",
            tenant_id=tenant_id,
            role=UserRole.MEMBER
        )
        owner.id = owner_id
        
        mock_project_repository.get_by_id.return_value = project
        mock_user_repository.get_by_id.return_value = owner
        mock_project_repository.delete.return_value = True
        
        # Execute
        result = await use_case.execute(
            project_id=project_id,
            user_id=owner_id,
            tenant_id=tenant_id
        )
        
        # Assert
        assert result is True
        mock_project_repository.delete.assert_called_once_with(project_id)
    
    @pytest.mark.asyncio
    async def test_successful_delete_by_admin(
        self, use_case, mock_project_repository, mock_user_repository
    ):
        """Test successful project deletion by admin."""
        # Setup
        tenant_id = uuid4()
        project_id = uuid4()
        admin_id = uuid4()
        
        project = Project(
            name="Project",
            description="Description",
            tenant_id=tenant_id,
            owner_id=uuid4()  # Different owner
        )
        project.id = project_id
        
        admin = User(
            email="admin@test.com",
            username="admin",
            hashed_password="hash",
            tenant_id=tenant_id,
            role=UserRole.ADMIN
        )
        admin.id = admin_id
        
        mock_project_repository.get_by_id.return_value = project
        mock_user_repository.get_by_id.return_value = admin
        mock_project_repository.delete.return_value = True
        
        # Execute
        result = await use_case.execute(
            project_id=project_id,
            user_id=admin_id,
            tenant_id=tenant_id
        )
        
        # Assert
        assert result is True
        mock_project_repository.delete.assert_called_once_with(project_id)
    
    @pytest.mark.asyncio
    async def test_delete_nonexistent_project(
        self, use_case, mock_project_repository
    ):
        """Test deleting non-existent project."""
        mock_project_repository.get_by_id.return_value = None
        
        with pytest.raises(EntityNotFoundError, match="Project not found"):
            await use_case.execute(
                project_id=uuid4(),
                user_id=uuid4(),
                tenant_id=uuid4()
            )
    
    @pytest.mark.asyncio
    async def test_delete_project_by_non_authorized_user(
        self, use_case, mock_project_repository, mock_user_repository
    ):
        """Test that members/managers cannot delete projects they don't own."""
        # Setup
        tenant_id = uuid4()
        project = Project(
            name="Project",
            description="Description",
            tenant_id=tenant_id,
            owner_id=uuid4()
        )
        
        manager = User(
            email="manager@test.com",
            username="manager",
            hashed_password="hash",
            tenant_id=tenant_id,
            role=UserRole.MANAGER
        )
        
        mock_project_repository.get_by_id.return_value = project
        mock_user_repository.get_by_id.return_value = manager
        
        with pytest.raises(AuthorizationError, match="Not authorized to delete this project"):
            await use_case.execute(
                project_id=project.id,
                user_id=manager.id,
                tenant_id=tenant_id
            )


class TestCreateTaskUseCase:
    """Test cases for CreateTaskUseCase."""
    
    @pytest.fixture
    def mock_task_repository(self):
        return AsyncMock()
    
    @pytest.fixture
    def mock_project_repository(self):
        return AsyncMock()
    
    @pytest.fixture
    def mock_user_repository(self):
        return AsyncMock()
    
    @pytest.fixture
    def use_case(self, mock_task_repository, mock_project_repository, mock_user_repository):
        return CreateTaskUseCase(
            task_repository=mock_task_repository,
            project_repository=mock_project_repository,
            user_repository=mock_user_repository
        )
    
    @pytest.mark.asyncio
    async def test_successful_task_creation(
        self, use_case, mock_task_repository, mock_project_repository, mock_user_repository
    ):
        """Test successful task creation."""
        # Setup
        tenant_id = uuid4()
        project_id = uuid4()
        creator_id = uuid4()
        
        project = Project(
            name="Project",
            description="Description",
            tenant_id=tenant_id,
            owner_id=creator_id,
            member_ids={creator_id}
        )
        project.id = project_id
        
        creator = User(
            email="creator@test.com",
            username="creator",
            hashed_password="hash",
            tenant_id=tenant_id
        )
        creator.id = creator_id
        
        task = Task(
            title="Test Task",
            description="Test Description",
            project_id=project_id,
            tenant_id=tenant_id,
            created_by_id=creator_id
        )
        
        mock_project_repository.get_by_id.return_value = project
        mock_user_repository.get_by_id.return_value = creator
        mock_task_repository.create.return_value = task
        
        # Execute
        result = await use_case.execute(
            title="Test Task",
            description="Test Description",
            project_id=project_id,
            created_by_id=creator_id,
            tenant_id=tenant_id
        )
        
        # Assert
        assert result.title == "Test Task"
        assert result.project_id == project_id
        assert result.created_by_id == creator_id
        
        mock_task_repository.create.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_task_creation_with_assignee(
        self, use_case, mock_task_repository, mock_project_repository, mock_user_repository
    ):
        """Test task creation with assignee."""
        # Setup
        tenant_id = uuid4()
        project_id = uuid4()
        creator_id = uuid4()
        assignee_id = uuid4()
        
        project = Project(
            name="Project",
            description="Description",
            tenant_id=tenant_id,
            owner_id=creator_id,
            member_ids={creator_id, assignee_id}
        )
        project.id = project_id
        
        creator = User(
            email="creator@test.com",
            username="creator",
            hashed_password="hash",
            tenant_id=tenant_id
        )
        creator.id = creator_id
        
        assignee = User(
            email="assignee@test.com",
            username="assignee",
            hashed_password="hash",
            tenant_id=tenant_id
        )
        assignee.id = assignee_id
        
        task = Task(
            title="Test Task",
            description="Test Description",
            project_id=project_id,
            tenant_id=tenant_id,
            created_by_id=creator_id,
            assigned_to_id=assignee_id
        )
        
        mock_project_repository.get_by_id.return_value = project
        mock_user_repository.get_by_id.side_effect = [creator, assignee]
        mock_task_repository.create.return_value = task
        
        # Execute
        result = await use_case.execute(
            title="Test Task",
            description="Test Description",
            project_id=project_id,
            created_by_id=creator_id,
            tenant_id=tenant_id,
            assigned_to_id=assignee_id
        )
        
        # Assert
        assert result.assigned_to_id == assignee_id
    
    @pytest.mark.asyncio
    async def test_task_creation_nonexistent_project(
        self, use_case, mock_project_repository
    ):
        """Test task creation with non-existent project."""
        mock_project_repository.get_by_id.return_value = None
        
        with pytest.raises(EntityNotFoundError, match="Project not found"):
            await use_case.execute(
                title="Test Task",
                description="Test Description",
                project_id=uuid4(),
                created_by_id=uuid4(),
                tenant_id=uuid4()
            )
    
    @pytest.mark.asyncio
    async def test_task_creation_by_non_member(
        self, use_case, mock_project_repository, mock_user_repository
    ):
        """Test that non-members cannot create tasks in project."""
        # Setup
        tenant_id = uuid4()
        project = Project(
            name="Project",
            description="Description",
            tenant_id=tenant_id,
            owner_id=uuid4(),
            member_ids={uuid4()}  # Different members
        )
        
        non_member = User(
            email="nonmember@test.com",
            username="nonmember",
            hashed_password="hash",
            tenant_id=tenant_id
        )
        
        mock_project_repository.get_by_id.return_value = project
        mock_user_repository.get_by_id.return_value = non_member
        
        with pytest.raises(AuthorizationError, match="Not authorized to create tasks in this project"):
            await use_case.execute(
                title="Test Task",
                description="Test Description",
                project_id=project.id,
                created_by_id=non_member.id,
                tenant_id=tenant_id
            )
    
    @pytest.mark.asyncio
    async def test_task_creation_with_invalid_assignee(
        self, use_case, mock_project_repository, mock_user_repository
    ):
        """Test task creation with invalid assignee."""
        # Setup
        tenant_id = uuid4()
        creator_id = uuid4()
        
        project = Project(
            name="Project",
            description="Description",
            tenant_id=tenant_id,
            owner_id=creator_id,
            member_ids={creator_id}
        )
        
        creator = User(
            email="creator@test.com",
            username="creator",
            hashed_password="hash",
            tenant_id=tenant_id
        )
        creator.id = creator_id
        
        mock_project_repository.get_by_id.return_value = project
        mock_user_repository.get_by_id.side_effect = [creator, None]  # Assignee doesn't exist
        
        with pytest.raises(ValidationError, match="Invalid assignee"):
            await use_case.execute(
                title="Test Task",
                description="Test Description",
                project_id=project.id,
                created_by_id=creator_id,
                tenant_id=tenant_id,
                assigned_to_id=uuid4()
            )
    
    @pytest.mark.asyncio
    async def test_task_creation_with_assignee_not_in_project(
        self, use_case, mock_project_repository, mock_user_repository
    ):
        """Test task creation with assignee not in project."""
        # Setup
        tenant_id = uuid4()
        creator_id = uuid4()
        assignee_id = uuid4()
        
        project = Project(
            name="Project",
            description="Description",
            tenant_id=tenant_id,
            owner_id=creator_id,
            member_ids={creator_id}  # Assignee not in members
        )
        
        creator = User(
            email="creator@test.com",
            username="creator",
            hashed_password="hash",
            tenant_id=tenant_id
        )
        creator.id = creator_id
        
        assignee = User(
            email="assignee@test.com",
            username="assignee",
            hashed_password="hash",
            tenant_id=tenant_id
        )
        assignee.id = assignee_id
        
        mock_project_repository.get_by_id.return_value = project
        mock_user_repository.get_by_id.side_effect = [creator, assignee]
        
        with pytest.raises(ValidationError, match="Assignee is not a member of the project"):
            await use_case.execute(
                title="Test Task",
                description="Test Description",
                project_id=project.id,
                created_by_id=creator_id,
                tenant_id=tenant_id,
                assigned_to_id=assignee_id
            )


class TestGetTasksUseCase:
    """Test cases for GetTasksUseCase."""
    
    @pytest.fixture
    def mock_task_repository(self):
        return AsyncMock()
    
    @pytest.fixture
    def mock_project_repository(self):
        return AsyncMock()
    
    @pytest.fixture
    def use_case(self, mock_task_repository, mock_project_repository):
        return GetTasksUseCase(
            task_repository=mock_task_repository,
            project_repository=mock_project_repository
        )
    
    @pytest.mark.asyncio
    async def test_get_tasks_by_project(self, use_case, mock_task_repository, mock_project_repository):
        """Test getting tasks filtered by project."""
        # Setup
        user_id = uuid4()
        tenant_id = uuid4()
        project_id = uuid4()
        
        project = Project(
            name="Project",
            description="Description",
            tenant_id=tenant_id,
            owner_id=user_id,
            member_ids={user_id}
        )
        project.id = project_id
        
        tasks = [
            Task(
                title="Task 1",
                description="",
                project_id=project_id,
                tenant_id=tenant_id,
                created_by_id=user_id
            ),
            Task(
                title="Task 2",
                description="",
                project_id=project_id,
                tenant_id=tenant_id,
                created_by_id=user_id
            )
        ]
        
        mock_project_repository.get_by_id.return_value = project
        mock_task_repository.get_by_project.return_value = tasks
        
        # Execute
        result = await use_case.execute(
            user_id=user_id,
            tenant_id=tenant_id,
            project_id=project_id
        )
        
        # Assert
        assert len(result) == 2
        assert all(t.project_id == project_id for t in result)
    
    @pytest.mark.asyncio
    async def test_get_tasks_assigned_to_user(self, use_case, mock_task_repository):
        """Test getting tasks assigned to user."""
        # Setup
        user_id = uuid4()
        tenant_id = uuid4()
        
        tasks = [
            Task(
                title="Assigned Task 1",
                description="",
                project_id=uuid4(),
                tenant_id=tenant_id,
                created_by_id=uuid4(),
                assigned_to_id=user_id
            ),
            Task(
                title="Assigned Task 2",
                description="",
                project_id=uuid4(),
                tenant_id=tenant_id,
                created_by_id=uuid4(),
                assigned_to_id=user_id
            )
        ]
        
        mock_task_repository.get_by_assignee.return_value = tasks
        
        # Execute
        result = await use_case.execute(
            user_id=user_id,
            tenant_id=tenant_id,
            assigned_to_me=True
        )
        
        # Assert
        assert len(result) == 2
        assert all(t.assigned_to_id == user_id for t in result)
    
    @pytest.mark.asyncio
    async def test_get_tasks_by_status(self, use_case, mock_task_repository):
        """Test getting tasks filtered by status."""
        # Setup
        user_id = uuid4()
        tenant_id = uuid4()
        
        tasks = [
            Task(
                title="Done Task 1",
                description="",
                project_id=uuid4(),
                tenant_id=tenant_id,
                created_by_id=user_id,
                status=TaskStatus.COMPLETED
            ),
            Task(
                title="Done Task 2",
                description="",
                project_id=uuid4(),
                tenant_id=tenant_id,
                created_by_id=user_id,
                status=TaskStatus.COMPLETED
            )
        ]
        
        mock_task_repository.get_by_status.return_value = tasks
        
        # Execute
        result = await use_case.execute(
            user_id=user_id,
            tenant_id=tenant_id,
            status=TaskStatus.COMPLETED
        )
        
        # Assert
        assert len(result) == 2
        assert all(t.status == TaskStatus.COMPLETED for t in result)
    
    @pytest.mark.asyncio
    async def test_get_tasks_from_accessible_projects(
        self, use_case, mock_task_repository, mock_project_repository
    ):
        """Test getting all tasks from projects user has access to."""
        # Setup
        user_id = uuid4()
        tenant_id = uuid4()
        
        owned_project = Project(
            name="Owned Project",
            description="",
            tenant_id=tenant_id,
            owner_id=user_id
        )
        
        member_project = Project(
            name="Member Project",
            description="",
            tenant_id=tenant_id,
            owner_id=uuid4(),
            member_ids={user_id}
        )
        
        mock_project_repository.get_by_member.return_value = [member_project]
        mock_project_repository.get_by_owner.return_value = [owned_project]
        
        # Tasks from different projects
        owned_tasks = [
            Task(
                title="Owned Task",
                description="",
                project_id=owned_project.id,
                tenant_id=tenant_id,
                created_by_id=user_id
            )
        ]
        
        member_tasks = [
            Task(
                title="Member Task",
                description="",
                project_id=member_project.id,
                tenant_id=tenant_id,
                created_by_id=uuid4()
            )
        ]
        
        mock_task_repository.get_by_project.side_effect = [owned_tasks, member_tasks]
        
        # Execute
        result = await use_case.execute(
            user_id=user_id,
            tenant_id=tenant_id
        )
        
        # Assert
        assert len(result) == 2
        task_titles = {t.title for t in result}
        assert task_titles == {"Owned Task", "Member Task"}
    
    @pytest.mark.asyncio
    async def test_get_tasks_no_access_to_project(
        self, use_case, mock_project_repository
    ):
        """Test getting tasks from project user has no access to."""
        # Setup
        project = Project(
            name="Private Project",
            description="",
            tenant_id=uuid4(),
            owner_id=uuid4(),
            member_ids={uuid4()}  # User not in members
        )
        
        mock_project_repository.get_by_id.return_value = project
        
        # Execute
        result = await use_case.execute(
            user_id=uuid4(),  # Different user
            tenant_id=uuid4(),
            project_id=project.id
        )
        
        # Assert
        assert result == []


class TestUpdateTaskUseCase:
    """Test cases for UpdateTaskUseCase."""
    
    @pytest.fixture
    def mock_task_repository(self):
        return AsyncMock()
    
    @pytest.fixture
    def mock_project_repository(self):
        return AsyncMock()
    
    @pytest.fixture
    def mock_user_repository(self):
        return AsyncMock()
    
    @pytest.fixture
    def use_case(self, mock_task_repository, mock_project_repository, mock_user_repository):
        return UpdateTaskUseCase(
            task_repository=mock_task_repository,
            project_repository=mock_project_repository,
            user_repository=mock_user_repository
        )
    
    @pytest.mark.asyncio
    async def test_successful_task_update(
        self, use_case, mock_task_repository, mock_project_repository
    ):
        """Test successful task update."""
        # Setup
        tenant_id = uuid4()
        task_id = uuid4()
        user_id = uuid4()
        project_id = uuid4()
        
        task = Task(
            title="Old Title",
            description="Old Description",
            project_id=project_id,
            tenant_id=tenant_id,
            created_by_id=user_id
        )
        task.id = task_id
        
        project = Project(
            name="Project",
            description="",
            tenant_id=tenant_id,
            owner_id=user_id,
            member_ids={user_id}
        )
        project.id = project_id
        
        mock_task_repository.get_by_id.return_value = task
        mock_project_repository.get_by_id.return_value = project
        mock_task_repository.update.return_value = task
        
        # Execute
        result = await use_case.execute(
            task_id=task_id,
            user_id=user_id,
            tenant_id=tenant_id,
            title="New Title",
            description="New Description",
            status=TaskStatus.IN_PROGRESS
        )
        
        # Assert
        mock_task_repository.update.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_update_task_assignee(
        self, use_case, mock_task_repository, mock_project_repository, mock_user_repository
    ):
        """Test updating task assignee."""
        # Setup
        tenant_id = uuid4()
        task_id = uuid4()
        user_id = uuid4()
        new_assignee_id = uuid4()
        project_id = uuid4()
        
        task = Task(
            title="Task",
            description="Description",
            project_id=project_id,
            tenant_id=tenant_id,
            created_by_id=user_id
        )
        task.id = task_id
        
        project = Project(
            name="Project",
            description="",
            tenant_id=tenant_id,
            owner_id=user_id,
            member_ids={user_id, new_assignee_id}
        )
        project.id = project_id
        
        new_assignee = User(
            email="assignee@test.com",
            username="assignee",
            hashed_password="hash",
            tenant_id=tenant_id
        )
        new_assignee.id = new_assignee_id
        
        mock_task_repository.get_by_id.return_value = task
        mock_project_repository.get_by_id.return_value = project
        mock_user_repository.get_by_id.return_value = new_assignee
        mock_task_repository.update.return_value = task
        
        # Execute
        result = await use_case.execute(
            task_id=task_id,
            user_id=user_id,
            tenant_id=tenant_id,
            assigned_to_id=new_assignee_id
        )
        
        # Assert
        mock_task_repository.update.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_update_nonexistent_task(
        self, use_case, mock_task_repository
    ):
        """Test updating non-existent task."""
        mock_task_repository.get_by_id.return_value = None
        
        with pytest.raises(EntityNotFoundError, match="Task not found"):
            await use_case.execute(
                task_id=uuid4(),
                user_id=uuid4(),
                tenant_id=uuid4(),
                title="New Title"
            )
    
    @pytest.mark.asyncio
    async def test_update_task_by_non_member(
        self, use_case, mock_task_repository, mock_project_repository
    ):
        """Test that non-members cannot update tasks."""
        # Setup
        tenant_id = uuid4()
        task = Task(
            title="Task",
            description="Description",
            project_id=uuid4(),
            tenant_id=tenant_id,
            created_by_id=uuid4()
        )
        
        project = Project(
            name="Project",
            description="",
            tenant_id=tenant_id,
            owner_id=uuid4(),
            member_ids={uuid4()}  # User not in members
        )
        
        mock_task_repository.get_by_id.return_value = task
        mock_project_repository.get_by_id.return_value = project
        
        with pytest.raises(AuthorizationError, match="Not authorized to update this task"):
            await use_case.execute(
                task_id=task.id,
                user_id=uuid4(),  # Non-member
                tenant_id=tenant_id,
                title="New Title"
            )
    
    @pytest.mark.asyncio
    async def test_unassign_task(
        self, use_case, mock_task_repository, mock_project_repository
    ):
        """Test unassigning a task."""
        # Setup
        tenant_id = uuid4()
        task_id = uuid4()
        user_id = uuid4()
        project_id = uuid4()
        
        task = Task(
            title="Task",
            description="Description",
            project_id=project_id,
            tenant_id=tenant_id,
            created_by_id=user_id,
            assigned_to_id=uuid4()  # Currently assigned
        )
        task.id = task_id
        
        project = Project(
            name="Project",
            description="",
            tenant_id=tenant_id,
            owner_id=user_id,
            member_ids={user_id}
        )
        project.id = project_id
        
        mock_task_repository.get_by_id.return_value = task
        mock_project_repository.get_by_id.return_value = project
        mock_task_repository.update.return_value = task
        
        # Execute - passing None or empty UUID to unassign
        result = await use_case.execute(
            task_id=task_id,
            user_id=user_id,
            tenant_id=tenant_id,
            assigned_to_id=None
        )
        
        # Assert
        mock_task_repository.update.assert_called_once()


class TestDeleteTaskUseCase:
    """Test cases for DeleteTaskUseCase."""
    
    @pytest.fixture
    def mock_task_repository(self):
        return AsyncMock()
    
    @pytest.fixture
    def mock_project_repository(self):
        return AsyncMock()
    
    @pytest.fixture
    def mock_user_repository(self):
        return AsyncMock()
    
    @pytest.fixture
    def use_case(self, mock_task_repository, mock_project_repository, mock_user_repository):
        return DeleteTaskUseCase(
            task_repository=mock_task_repository,
            project_repository=mock_project_repository,
            user_repository=mock_user_repository
        )
    
    @pytest.mark.asyncio
    async def test_successful_delete_by_creator(
        self, use_case, mock_task_repository, mock_project_repository, mock_user_repository
    ):
        """Test successful task deletion by creator."""
        # Setup
        tenant_id = uuid4()
        task_id = uuid4()
        creator_id = uuid4()
        project_id = uuid4()
        
        task = Task(
            title="Task",
            description="Description",
            project_id=project_id,
            tenant_id=tenant_id,
            created_by_id=creator_id
        )
        task.id = task_id
        
        project = Project(
            name="Project",
            description="",
            tenant_id=tenant_id,
            owner_id=uuid4(),
            member_ids={creator_id}
        )
        project.id = project_id
        
        creator = User(
            email="creator@test.com",
            username="creator",
            hashed_password="hash",
            tenant_id=tenant_id,
            role=UserRole.MEMBER
        )
        creator.id = creator_id
        
        mock_task_repository.get_by_id.return_value = task
        mock_project_repository.get_by_id.return_value = project
        mock_user_repository.get_by_id.return_value = creator
        mock_task_repository.delete.return_value = True
        
        # Execute
        result = await use_case.execute(
            task_id=task_id,
            user_id=creator_id,
            tenant_id=tenant_id
        )
        
        # Assert
        assert result is True
        mock_task_repository.delete.assert_called_once_with(task_id)
    
    @pytest.mark.asyncio
    async def test_successful_delete_by_project_owner(
        self, use_case, mock_task_repository, mock_project_repository, mock_user_repository
    ):
        """Test successful task deletion by project owner."""
        # Setup
        tenant_id = uuid4()
        task_id = uuid4()
        owner_id = uuid4()
        project_id = uuid4()
        
        task = Task(
            title="Task",
            description="Description",
            project_id=project_id,
            tenant_id=tenant_id,
            created_by_id=uuid4()  # Different creator
        )
        task.id = task_id
        
        project = Project(
            name="Project",
            description="",
            tenant_id=tenant_id,
            owner_id=owner_id
        )
        project.id = project_id
        
        owner = User(
            email="owner@test.com",
            username="owner",
            hashed_password="hash",
            tenant_id=tenant_id,
            role=UserRole.MEMBER
        )
        owner.id = owner_id
        
        mock_task_repository.get_by_id.return_value = task
        mock_project_repository.get_by_id.return_value = project
        mock_user_repository.get_by_id.return_value = owner
        mock_task_repository.delete.return_value = True
        
        # Execute
        result = await use_case.execute(
            task_id=task_id,
            user_id=owner_id,
            tenant_id=tenant_id
        )
        
        # Assert
        assert result is True
        mock_task_repository.delete.assert_called_once_with(task_id)
    
    @pytest.mark.asyncio
    async def test_successful_delete_by_admin(
        self, use_case, mock_task_repository, mock_project_repository, mock_user_repository
    ):
        """Test successful task deletion by admin."""
        # Setup
        tenant_id = uuid4()
        task_id = uuid4()
        admin_id = uuid4()
        project_id = uuid4()
        
        task = Task(
            title="Task",
            description="Description",
            project_id=project_id,
            tenant_id=tenant_id,
            created_by_id=uuid4()
        )
        task.id = task_id
        
        project = Project(
            name="Project",
            description="",
            tenant_id=tenant_id,
            owner_id=uuid4()
        )
        project.id = project_id
        
        admin = User(
            email="admin@test.com",
            username="admin",
            hashed_password="hash",
            tenant_id=tenant_id,
            role=UserRole.ADMIN
        )
        admin.id = admin_id
        
        mock_task_repository.get_by_id.return_value = task
        mock_project_repository.get_by_id.return_value = project
        mock_user_repository.get_by_id.return_value = admin
        mock_task_repository.delete.return_value = True
        
        # Execute
        result = await use_case.execute(
            task_id=task_id,
            user_id=admin_id,
            tenant_id=tenant_id
        )
        
        # Assert
        assert result is True
        mock_task_repository.delete.assert_called_once_with(task_id)
    
    @pytest.mark.asyncio
    async def test_delete_nonexistent_task(
        self, use_case, mock_task_repository
    ):
        """Test deleting non-existent task."""
        mock_task_repository.get_by_id.return_value = None
        
        with pytest.raises(EntityNotFoundError, match="Task not found"):
            await use_case.execute(
                task_id=uuid4(),
                user_id=uuid4(),
                tenant_id=uuid4()
            )
    
    @pytest.mark.asyncio
    async def test_delete_task_by_non_authorized_user(
        self, use_case, mock_task_repository, mock_project_repository, mock_user_repository
    ):
        """Test that regular members cannot delete tasks they didn't create."""
        # Setup
        tenant_id = uuid4()
        task = Task(
            title="Task",
            description="Description",
            project_id=uuid4(),
            tenant_id=tenant_id,
            created_by_id=uuid4()  # Different creator
        )
        
        project = Project(
            name="Project",
            description="",
            tenant_id=tenant_id,
            owner_id=uuid4()  # Different owner
        )
        
        member = User(
            email="member@test.com",
            username="member",
            hashed_password="hash",
            tenant_id=tenant_id,
            role=UserRole.MEMBER
        )
        
        mock_task_repository.get_by_id.return_value = task
        mock_project_repository.get_by_id.return_value = project
        mock_user_repository.get_by_id.return_value = member
        
        with pytest.raises(AuthorizationError, match="Not authorized to delete this task"):
            await use_case.execute(
                task_id=task.id,
                user_id=member.id,
                tenant_id=tenant_id
            )
