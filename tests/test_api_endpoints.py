"""Test API endpoints."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi import FastAPI
from fastapi.testclient import TestClient
from uuid import uuid4, UUID
from datetime import datetime, date

from api.v1.router import api_v1_router as api_router
from api.dependencies.auth import get_current_user, get_current_active_user
from api.schemas.auth import LoginRequest, RegisterRequest, UserResponse
from api.schemas.project import ProjectCreate, ProjectResponse
from api.schemas.task import TaskCreate, TaskResponse

from domain.entities.tenant import Tenant
from domain.entities.user import User, UserRole
from domain.entities.project import Project, ProjectStatus
from domain.entities.task import Task, TaskStatus, TaskPriority


# Create test app
app = FastAPI()
app.include_router(api_router, prefix="/api/v1")


# Mock dependencies
@pytest.fixture
def mock_get_session():
    """Mock database session dependency."""
    return AsyncMock()


@pytest.fixture
def mock_current_user():
    """Mock current user dependency."""
    user = User(
        id=UUID("00000000-0000-0000-0000-000000000001"),
        email="test@example.com",
        username="testuser",
        hashed_password="hashed_password",
        tenant_id=UUID("00000000-0000-0000-0000-000000000002"),
        first_name="Test",
        last_name="User",
        role=UserRole.ADMIN
    )
    return user


@pytest.fixture
def client(mock_get_session, mock_current_user):
    """Create test client with mocked dependencies."""
    
    # Override dependencies
    app.dependency_overrides[get_current_user] = lambda: mock_current_user
    app.dependency_overrides[get_current_active_user] = lambda: mock_current_user
    
    # Create test client
    test_client = TestClient(app)
    
    yield test_client
    
    # Clean up
    app.dependency_overrides = {}


class TestAuthEndpoints:
    """Test authentication endpoints."""
    
    @patch("api.v1.endpoints.auth.UserRepositoryImpl")
    @patch("api.v1.endpoints.auth.PasswordServiceImpl")
    @patch("api.v1.endpoints.auth.TokenServiceImpl")
    @patch("api.v1.endpoints.auth.LoginUseCase")
    def test_login_success(
        self, mock_login_use_case, mock_token_service, mock_password_service, mock_user_repo, client
    ):
        """Test successful login."""
        # Setup mocks
        mock_login_instance = AsyncMock()
        mock_login_use_case.return_value = mock_login_instance
        
        # Mock use case result
        mock_login_instance.execute.return_value = {
            "access_token": "test_token",
            "token_type": "bearer",
            "user": {
                "id": "00000000-0000-0000-0000-000000000001",
                "email": "test@example.com",
                "username": "testuser",
                "full_name": "Test User",
                "role": "admin",
                "tenant_id": "00000000-0000-0000-0000-000000000002",
                "is_active": True,
                "is_verified": True
            }
        }
        
        # Make request
        response = client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com", "password": "password"}
        )
        
        # Assert response
        assert response.status_code == 200
        data = response.json()
        assert data["access_token"] == "test_token"
        assert data["token_type"] == "bearer"
        assert data["user"]["email"] == "test@example.com"
        
        # Verify mocks
        mock_login_instance.execute.assert_called_once_with("test@example.com", "password")
    
    @patch("api.v1.endpoints.auth.UserRepositoryImpl")
    @patch("api.v1.endpoints.auth.PasswordServiceImpl")
    @patch("api.v1.endpoints.auth.TokenServiceImpl")
    @patch("api.v1.endpoints.auth.LoginUseCase")
    def test_login_failure(
        self, mock_login_use_case, mock_token_service, mock_password_service, mock_user_repo, client
    ):
        """Test login failure."""
        # Setup mocks
        mock_login_instance = AsyncMock()
        mock_login_use_case.return_value = mock_login_instance
        
        # Mock use case to raise exception
        from domain.exceptions.auth import AuthenticationError
        mock_login_instance.execute.side_effect = AuthenticationError("Invalid credentials")
        
        # Make request
        response = client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com", "password": "wrong_password"}
        )
        
        # Assert response
        assert response.status_code == 401
        data = response.json()
        assert "Invalid credentials" in data["detail"]
    
    @patch("api.v1.endpoints.auth.UserRepositoryImpl")
    @patch("api.v1.endpoints.auth.TenantRepositoryImpl")
    @patch("api.v1.endpoints.auth.PasswordServiceImpl")
    @patch("api.v1.endpoints.auth.TokenServiceImpl")
    @patch("api.v1.endpoints.auth.RegisterUseCase")
    def test_register_success(
        self, mock_register_use_case, mock_token_service, mock_password_service, 
        mock_tenant_repo, mock_user_repo, client
    ):
        """Test successful registration."""
        # Setup mocks
        mock_register_instance = AsyncMock()
        mock_register_use_case.return_value = mock_register_instance
        
        # Mock use case result
        mock_register_instance.execute.return_value = {
            "access_token": "new_token",
            "token_type": "bearer",
            "user": {
                "id": "00000000-0000-0000-0000-000000000003",
                "email": "new@example.com",
                "username": "newuser",
                "full_name": "New User",
                "role": "admin",
                "tenant_id": "00000000-0000-0000-0000-000000000004",
                "is_active": True,
                "is_verified": False
            }
        }
        
        # Make request
        response = client.post(
            "/api/v1/auth/register",
            json={
                "email": "new@example.com",
                "username": "newuser",
                "password": "password",
                "first_name": "New",
                "last_name": "User",
                "tenant_name": "New Tenant",
                "tenant_domain": "newtenant"
            }
        )
        
        # Assert response
        assert response.status_code == 200
        data = response.json()
        assert data["access_token"] == "new_token"
        assert data["user"]["email"] == "new@example.com"
        assert data["user"]["username"] == "newuser"
        
        # Verify mocks
        mock_register_instance.execute.assert_called_once()


class TestProjectEndpoints:
    """Test project endpoints."""
    
    @patch("api.v1.endpoints.projects.ProjectRepositoryImpl")
    @patch("api.v1.endpoints.projects.CreateProjectUseCase")
    def test_create_project(self, mock_create_project_use_case, mock_project_repo, client, mock_current_user):
        """Test creating a project."""
        # Setup mocks
        mock_use_case_instance = AsyncMock()
        mock_create_project_use_case.return_value = mock_use_case_instance
        
        # Mock project creation
        project_id = uuid4()
        created_project = Project(
            id=project_id,
            name="New Project",
            description="Project description",
            tenant_id=mock_current_user.tenant_id,
            owner_id=mock_current_user.id,
            status=ProjectStatus.ACTIVE,
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        mock_use_case_instance.execute.return_value = created_project
        
        # Make request
        response = client.post(
            "/api/v1/projects/",
            json={
                "name": "New Project",
                "description": "Project description",
                "start_date": datetime.now().isoformat(),
                "end_date": None
            }
        )
        
        # Assert response
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "New Project"
        assert data["description"] == "Project description"
        assert data["owner_id"] == str(mock_current_user.id)
        
        # Verify mocks
        mock_use_case_instance.execute.assert_called_once()
    
    @patch("api.v1.endpoints.projects.ProjectRepositoryImpl")
    def test_get_project(self, mock_project_repo, client, mock_current_user):
        """Test getting a specific project."""
        # Setup mocks
        project_id = UUID("00000000-0000-0000-0000-000000000005")
        project = Project(
            id=project_id,
            name="Test Project",
            description="Project description",
            tenant_id=mock_current_user.tenant_id,
            owner_id=mock_current_user.id,
            status=ProjectStatus.ACTIVE,
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        
        # Add the current user to project members
        project.add_member(mock_current_user.id)
        
        # Mock repository get_by_id with async mock
        mock_repo_instance = AsyncMock()
        mock_project_repo.return_value = mock_repo_instance
        mock_repo_instance.get_by_id.return_value = project
        
        # Make request
        response = client.get(f"/api/v1/projects/{project_id}")
        
        # Assert response
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == str(project_id)
        assert data["name"] == "Test Project"
        
        # Verify mocks
        mock_project_repo.return_value.get_by_id.assert_called_once_with(project_id)


class TestTaskEndpoints:
    """Test task endpoints."""
    
    @patch("api.v1.endpoints.tasks.TaskRepositoryImpl")
    @patch("api.v1.endpoints.tasks.ProjectRepositoryImpl")
    @patch("api.v1.endpoints.tasks.CreateTaskUseCase")
    def test_create_task(
        self, mock_create_task_use_case, mock_project_repo, mock_task_repo, client, mock_current_user
    ):
        """Test creating a task."""
        # Setup mocks
        mock_use_case_instance = AsyncMock()
        mock_create_task_use_case.return_value = mock_use_case_instance
        
        # Mock task creation
        project_id = UUID("00000000-0000-0000-0000-000000000005")
        task_id = uuid4()
        created_task = Task(
            id=task_id,
            title="New Task",
            description="Task description",
            project_id=project_id,
            tenant_id=mock_current_user.tenant_id,
            created_by_id=mock_current_user.id,
            status=TaskStatus.TODO,
            priority=TaskPriority.HIGH,
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        mock_use_case_instance.execute.return_value = created_task
        
        # Make request
        response = client.post(
            "/api/v1/tasks/",
            json={
                "title": "New Task",
                "description": "Task description",
                "project_id": str(project_id),
                "priority": "high",
                "due_date": None
            }
        )
        
        # Assert response
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "New Task"
        assert data["description"] == "Task description"
        assert data["project_id"] == str(project_id)
        assert data["created_by_id"] == str(mock_current_user.id)
        
        # Verify mocks
        mock_use_case_instance.execute.assert_called_once()
    
    @patch("api.v1.endpoints.tasks.ProjectRepositoryImpl")
    @patch("api.v1.endpoints.tasks.TaskRepositoryImpl")
    def test_get_task(self, mock_task_repo, mock_project_repo, client, mock_current_user):
        """Test getting a specific task."""
        # Setup mocks
        project_id = UUID("00000000-0000-0000-0000-000000000005")
        task_id = UUID("00000000-0000-0000-0000-000000000006")
        
        # Create task
        task = Task(
            id=task_id,
            title="Test Task",
            description="Task description",
            project_id=project_id,
            tenant_id=mock_current_user.tenant_id,
            created_by_id=mock_current_user.id,
            status=TaskStatus.TODO,
            priority=TaskPriority.MEDIUM,
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        
        # Create project
        project = Project(
            id=project_id,
            name="Test Project",
            description="Project description",
            tenant_id=mock_current_user.tenant_id,
            owner_id=mock_current_user.id,
            status=ProjectStatus.ACTIVE,
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        
        # Add the current user to project members
        project.add_member(mock_current_user.id)
        
        # Mock repository methods with async mocks
        task_repo_instance = AsyncMock()
        project_repo_instance = AsyncMock()
        mock_task_repo.return_value = task_repo_instance
        mock_project_repo.return_value = project_repo_instance
        task_repo_instance.get_by_id.return_value = task
        project_repo_instance.get_by_id.return_value = project
        
        # Make request
        response = client.get(f"/api/v1/tasks/{task_id}")
        
        # Assert response
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == str(task_id)
        assert data["title"] == "Test Task"
        
        # Verify mocks
        mock_task_repo.return_value.get_by_id.assert_called_once_with(task_id)
        mock_project_repo.return_value.get_by_id.assert_called_once_with(project_id)