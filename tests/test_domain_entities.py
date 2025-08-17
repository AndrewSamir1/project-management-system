"""Test domain entities."""

import pytest
from datetime import datetime
from uuid import uuid4

from domain.entities.tenant import Tenant
from domain.entities.user import User, UserRole
from domain.entities.project import Project, ProjectStatus
from domain.entities.task import Task, TaskStatus, TaskPriority


class TestTenantEntity:
    """Test Tenant domain entity."""
    
    def test_create_tenant(self):
        """Test creating a tenant."""
        tenant = Tenant(
            name="ACME Corp",
            domain="acme"
        )
        
        assert tenant.name == "ACME Corp"
        assert tenant.domain == "acme"
        assert tenant.is_active is True
        assert isinstance(tenant.id, type(uuid4()))
        assert isinstance(tenant.created_at, datetime)
        assert isinstance(tenant.updated_at, datetime)
    
    def test_tenant_validation(self):
        """Test tenant validation."""
        with pytest.raises(ValueError, match="Tenant name cannot be empty"):
            Tenant(name="", domain="test")
        
        with pytest.raises(ValueError, match="Tenant domain cannot be empty"):
            Tenant(name="Test", domain="")
        
        with pytest.raises(ValueError, match="Tenant name must be at least 2 characters"):
            Tenant(name="A", domain="test")
    
    def test_tenant_deactivate(self):
        """Test tenant deactivation."""
        tenant = Tenant(name="Test Corp", domain="test")
        assert tenant.is_active is True
        
        tenant.deactivate()
        assert tenant.is_active is False


class TestUserEntity:
    """Test User domain entity."""
    
    def test_create_user(self):
        """Test creating a user."""
        tenant_id = uuid4()
        user = User(
            email="john@test.com",
            username="johndoe",
            hashed_password="hashed_password",
            tenant_id=tenant_id,
            first_name="John",
            last_name="Doe"
        )
        
        assert user.email == "john@test.com"
        assert user.username == "johndoe"
        assert user.tenant_id == tenant_id
        assert user.first_name == "John"
        assert user.last_name == "Doe"
        assert user.role == UserRole.MEMBER
        assert user.is_active is True
        assert user.is_verified is False
    
    def test_user_validation(self):
        """Test user validation."""
        tenant_id = uuid4()
        
        with pytest.raises(ValueError, match="Email cannot be empty"):
            User(
                email="",
                username="test",
                hashed_password="hash",
                tenant_id=tenant_id
            )
        
        with pytest.raises(ValueError, match="Username cannot be empty"):
            User(
                email="test@test.com",
                username="",
                hashed_password="hash",
                tenant_id=tenant_id
            )
    
    def test_user_full_name(self):
        """Test user full name property."""
        tenant_id = uuid4()
        user = User(
            email="john@test.com",
            username="johndoe",
            hashed_password="hash",
            tenant_id=tenant_id,
            first_name="John",
            last_name="Doe"
        )
        
        assert user.full_name == "John Doe"
        
        # Test with empty names
        user_no_name = User(
            email="jane@test.com",
            username="janedoe",
            hashed_password="hash",
            tenant_id=tenant_id
        )
        
        assert user_no_name.full_name == "janedoe"
    
    def test_user_roles(self):
        """Test user role methods."""
        tenant_id = uuid4()
        
        # Admin user
        admin = User(
            email="admin@test.com",
            username="admin",
            hashed_password="hash",
            tenant_id=tenant_id,
            role=UserRole.ADMIN
        )
        
        assert admin.is_admin() is True
        assert admin.is_manager() is False
        assert admin.can_manage_projects() is True
        
        # Manager user
        manager = User(
            email="manager@test.com",
            username="manager",
            hashed_password="hash",
            tenant_id=tenant_id,
            role=UserRole.MANAGER
        )
        
        assert manager.is_admin() is False
        assert manager.is_manager() is True
        assert manager.can_manage_projects() is True
        
        # Member user
        member = User(
            email="member@test.com",
            username="member",
            hashed_password="hash",
            tenant_id=tenant_id,
            role=UserRole.MEMBER
        )
        
        assert member.is_admin() is False
        assert member.is_manager() is False
        assert member.can_manage_projects() is False


class TestProjectEntity:
    """Test Project domain entity."""
    
    def test_create_project(self):
        """Test creating a project."""
        tenant_id = uuid4()
        owner_id = uuid4()
        
        project = Project(
            name="Test Project",
            description="Test description",
            tenant_id=tenant_id,
            owner_id=owner_id
        )
        
        assert project.name == "Test Project"
        assert project.description == "Test description"
        assert project.tenant_id == tenant_id
        assert project.owner_id == owner_id
        assert project.status == ProjectStatus.ACTIVE
        assert len(project.member_ids) == 0
    
    def test_project_validation(self):
        """Test project validation."""
        tenant_id = uuid4()
        owner_id = uuid4()
        
        with pytest.raises(ValueError, match="Project name cannot be empty"):
            Project(
                name="",
                description="Test",
                tenant_id=tenant_id,
                owner_id=owner_id
            )
    
    def test_project_members(self):
        """Test project member management."""
        tenant_id = uuid4()
        owner_id = uuid4()
        member_id = uuid4()
        
        project = Project(
            name="Test Project",
            description="Test description",
            tenant_id=tenant_id,
            owner_id=owner_id
        )
        
        # Test is_member for owner
        assert project.is_member(owner_id) is True
        
        # Add member
        project.add_member(member_id)
        assert project.is_member(member_id) is True
        assert len(project.member_ids) == 1
        
        # Remove member
        project.remove_member(member_id)
        assert project.is_member(member_id) is False
        assert len(project.member_ids) == 0


class TestTaskEntity:
    """Test Task domain entity."""
    
    def test_create_task(self):
        """Test creating a task."""
        tenant_id = uuid4()
        project_id = uuid4()
        created_by_id = uuid4()
        
        task = Task(
            title="Test Task",
            description="Test description",
            project_id=project_id,
            tenant_id=tenant_id,
            created_by_id=created_by_id
        )
        
        assert task.title == "Test Task"
        assert task.description == "Test description"
        assert task.project_id == project_id
        assert task.tenant_id == tenant_id
        assert task.created_by_id == created_by_id
        assert task.status == TaskStatus.TODO
        assert task.priority == TaskPriority.MEDIUM
        assert task.assigned_to_id is None
    
    def test_task_validation(self):
        """Test task validation."""
        tenant_id = uuid4()
        project_id = uuid4()
        created_by_id = uuid4()
        
        with pytest.raises(ValueError, match="Task title cannot be empty"):
            Task(
                title="",
                description="Test",
                project_id=project_id,
                tenant_id=tenant_id,
                created_by_id=created_by_id
            )
    
    def test_task_status_management(self):
        """Test task status management."""
        tenant_id = uuid4()
        project_id = uuid4()
        created_by_id = uuid4()
        
        task = Task(
            title="Test Task",
            description="Test description",
            project_id=project_id,
            tenant_id=tenant_id,
            created_by_id=created_by_id
        )
        
        # Start task
        task.start()
        assert task.status == TaskStatus.IN_PROGRESS
        
        # Complete task
        task.complete()
        assert task.status == TaskStatus.COMPLETED
        assert task.completed_at is not None
        assert task.is_completed() is True
    
    def test_task_assignment(self):
        """Test task assignment."""
        tenant_id = uuid4()
        project_id = uuid4()
        created_by_id = uuid4()
        assignee_id = uuid4()
        
        task = Task(
            title="Test Task",
            description="Test description",
            project_id=project_id,
            tenant_id=tenant_id,
            created_by_id=created_by_id
        )
        
        # Assign task
        task.assign_to(assignee_id)
        assert task.assigned_to_id == assignee_id
        assert task.is_assigned_to(assignee_id) is True
        
        # Unassign task
        task.unassign()
        assert task.assigned_to_id is None
        assert task.is_assigned_to(assignee_id) is False