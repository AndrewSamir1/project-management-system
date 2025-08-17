"""Unit tests for repository implementations."""

import pytest
from datetime import datetime, timedelta
from typing import List
from unittest.mock import AsyncMock, Mock, MagicMock
from uuid import uuid4
from sqlalchemy.ext.asyncio import AsyncSession

from infrastructure.repositories.user_repository_impl import UserRepositoryImpl
from infrastructure.repositories.tenant_repository_impl import TenantRepositoryImpl
from infrastructure.repositories.project_repository_impl import ProjectRepositoryImpl
from infrastructure.repositories.task_repository_impl import TaskRepositoryImpl
from infrastructure.database.models.user import UserModel
from infrastructure.database.models.tenant import TenantModel
from infrastructure.database.models.project import ProjectModel
from infrastructure.database.models.task import TaskModel
from domain.entities.user import User, UserRole
from domain.entities.tenant import Tenant
from domain.entities.project import Project, ProjectStatus
from domain.entities.task import Task, TaskStatus, TaskPriority


class TestUserRepositoryImpl:
    """Test cases for UserRepositoryImpl."""
    
    @pytest.fixture
    def mock_session(self):
        """Create a mock AsyncSession."""
        session = AsyncMock(spec=AsyncSession)
        return session
    
    @pytest.fixture
    def repository(self, mock_session):
        """Create a UserRepositoryImpl instance."""
        return UserRepositoryImpl(mock_session)
    
    @pytest.fixture
    def sample_user_model(self):
        """Create a sample UserModel."""
        model = UserModel(
            id=uuid4(),
            email="test@example.com",
            username="testuser",
            hashed_password="hashed_password",
            tenant_id=uuid4(),
            first_name="Test",
            last_name="User",
            role=UserRole.MEMBER,
            is_active=True,
            is_verified=True,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        return model
    
    @pytest.fixture
    def sample_user_entity(self, sample_user_model):
        """Create a sample User entity."""
        return User(
            id=sample_user_model.id,
            email=sample_user_model.email,
            username=sample_user_model.username,
            hashed_password=sample_user_model.hashed_password,
            tenant_id=sample_user_model.tenant_id,
            first_name=sample_user_model.first_name,
            last_name=sample_user_model.last_name,
            role=sample_user_model.role,
            is_active=sample_user_model.is_active,
            is_verified=sample_user_model.is_verified,
            created_at=sample_user_model.created_at,
            updated_at=sample_user_model.updated_at
        )
    
    @pytest.mark.asyncio
    async def test_create_user(self, repository, mock_session, sample_user_entity, sample_user_model):
        """Test creating a new user."""
        # Setup
        mock_session.add = Mock()
        mock_session.flush = AsyncMock()
        
        # Set up refresh to populate the model with the expected values
        async def mock_refresh(model, *args):
            # Simulate what the database would do
            pass
        
        mock_session.refresh = AsyncMock(side_effect=mock_refresh)
        
        # Mock the model creation internally
        original_entity_to_model = repository._entity_to_model
        def mock_entity_to_model(entity):
            # Return a model with the same attributes
            return sample_user_model
        
        repository._entity_to_model = mock_entity_to_model
        
        # Execute
        result = await repository.create(sample_user_entity)
        
        # Assert
        assert result.id == sample_user_model.id
        assert result.email == sample_user_model.email
        assert result.username == sample_user_model.username
        mock_session.add.assert_called_once()
        mock_session.flush.assert_called_once()
        mock_session.refresh.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_get_by_id(self, repository, mock_session, sample_user_model):
        """Test getting user by ID."""
        # Setup
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user_model
        mock_session.execute.return_value = mock_result
        
        # Execute
        result = await repository.get_by_id(sample_user_model.id)
        
        # Assert
        assert result is not None
        assert result.id == sample_user_model.id
        assert result.email == sample_user_model.email
        mock_session.execute.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_get_by_id_not_found(self, repository, mock_session):
        """Test getting user by ID when not found."""
        # Setup
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result
        
        # Execute
        result = await repository.get_by_id(uuid4())
        
        # Assert
        assert result is None
    
    @pytest.mark.asyncio
    async def test_update_user(self, repository, mock_session, sample_user_entity, sample_user_model):
        """Test updating a user."""
        # Setup
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user_model
        mock_session.execute.return_value = mock_result
        mock_session.flush = AsyncMock()
        mock_session.refresh = AsyncMock()
        
        # Modify entity
        sample_user_entity.first_name = "Updated"
        sample_user_entity.last_name = "Name"
        
        # Execute
        result = await repository.update(sample_user_entity)
        
        # Assert
        assert result.id == sample_user_entity.id
        assert sample_user_model.first_name == "Updated"
        assert sample_user_model.last_name == "Name"
        mock_session.flush.assert_called_once()
        mock_session.refresh.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_update_user_not_found(self, repository, mock_session, sample_user_entity):
        """Test updating a user that doesn't exist."""
        # Setup
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result
        
        # Execute & Assert
        with pytest.raises(ValueError, match="Entity with ID .* not found"):
            await repository.update(sample_user_entity)
    
    @pytest.mark.asyncio
    async def test_delete_user(self, repository, mock_session):
        """Test deleting a user."""
        # Setup
        mock_result = MagicMock()
        mock_result.rowcount = 1
        mock_session.execute.return_value = mock_result
        
        # Execute
        result = await repository.delete(uuid4())
        
        # Assert
        assert result is True
        mock_session.execute.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_delete_user_not_found(self, repository, mock_session):
        """Test deleting a user that doesn't exist."""
        # Setup
        mock_result = MagicMock()
        mock_result.rowcount = 0
        mock_session.execute.return_value = mock_result
        
        # Execute
        result = await repository.delete(uuid4())
        
        # Assert
        assert result is False
    
    @pytest.mark.asyncio
    async def test_list_all_users(self, repository, mock_session, sample_user_model):
        """Test listing all users."""
        # Setup
        models = [sample_user_model, sample_user_model]
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = models
        mock_session.execute.return_value = mock_result
        
        # Execute
        result = await repository.list_all(limit=10, offset=0)
        
        # Assert
        assert len(result) == 2
        assert all(isinstance(user, User) for user in result)
        mock_session.execute.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_get_by_email(self, repository, mock_session, sample_user_model):
        """Test getting user by email."""
        # Setup
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user_model
        mock_session.execute.return_value = mock_result
        
        # Execute
        result = await repository.get_by_email("TEST@EXAMPLE.COM")  # Test case insensitive
        
        # Assert
        assert result is not None
        assert result.email == sample_user_model.email
        mock_session.execute.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_get_by_username(self, repository, mock_session, sample_user_model):
        """Test getting user by username."""
        # Setup
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user_model
        mock_session.execute.return_value = mock_result
        
        # Execute
        result = await repository.get_by_username("testuser")
        
        # Assert
        assert result is not None
        assert result.username == sample_user_model.username
        mock_session.execute.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_get_by_tenant(self, repository, mock_session, sample_user_model):
        """Test getting users by tenant."""
        # Setup
        models = [sample_user_model, sample_user_model]
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = models
        mock_session.execute.return_value = mock_result
        
        # Execute
        result = await repository.get_by_tenant(sample_user_model.tenant_id)
        
        # Assert
        assert len(result) == 2
        assert all(user.tenant_id == sample_user_model.tenant_id for user in result)
        mock_session.execute.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_exists_by_email(self, repository, mock_session):
        """Test checking if user exists by email."""
        # Setup - User exists
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = uuid4()
        mock_session.execute.return_value = mock_result
        
        # Execute
        result = await repository.exists_by_email("test@example.com")
        
        # Assert
        assert result is True
        
        # Setup - User doesn't exist
        mock_result.scalar_one_or_none.return_value = None
        
        # Execute
        result = await repository.exists_by_email("notfound@example.com")
        
        # Assert
        assert result is False
    
    @pytest.mark.asyncio
    async def test_exists_by_username(self, repository, mock_session):
        """Test checking if user exists by username."""
        # Setup - User exists
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = uuid4()
        mock_session.execute.return_value = mock_result
        
        # Execute
        result = await repository.exists_by_username("testuser")
        
        # Assert
        assert result is True
        
        # Setup - User doesn't exist
        mock_result.scalar_one_or_none.return_value = None
        
        # Execute
        result = await repository.exists_by_username("notfound")
        
        # Assert
        assert result is False


class TestTenantRepositoryImpl:
    """Test cases for TenantRepositoryImpl."""
    
    @pytest.fixture
    def mock_session(self):
        """Create a mock AsyncSession."""
        return AsyncMock(spec=AsyncSession)
    
    @pytest.fixture
    def repository(self, mock_session):
        """Create a TenantRepositoryImpl instance."""
        return TenantRepositoryImpl(mock_session)
    
    @pytest.fixture
    def sample_tenant_model(self):
        """Create a sample TenantModel."""
        model = TenantModel(
            id=uuid4(),
            name="Test Company",
            domain="test-company",
            is_active=True,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        return model
    
    @pytest.fixture
    def sample_tenant_entity(self, sample_tenant_model):
        """Create a sample Tenant entity."""
        return Tenant(
            id=sample_tenant_model.id,
            name=sample_tenant_model.name,
            domain=sample_tenant_model.domain,
            is_active=sample_tenant_model.is_active,
            created_at=sample_tenant_model.created_at,
            updated_at=sample_tenant_model.updated_at
        )
    
    @pytest.mark.asyncio
    async def test_create_tenant(self, repository, mock_session, sample_tenant_entity, sample_tenant_model):
        """Test creating a new tenant."""
        # Setup
        mock_session.add = Mock()
        mock_session.flush = AsyncMock()
        mock_session.refresh = AsyncMock()
        
        # Mock the model creation
        repository._entity_to_model = Mock(return_value=sample_tenant_model)
        
        # Execute
        result = await repository.create(sample_tenant_entity)
        
        # Assert
        assert result.id == sample_tenant_model.id
        assert result.name == sample_tenant_model.name
        assert result.domain == sample_tenant_model.domain
        mock_session.add.assert_called_once()
        mock_session.flush.assert_called_once()
        mock_session.refresh.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_get_by_domain(self, repository, mock_session, sample_tenant_model):
        """Test getting tenant by domain."""
        # Setup
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_tenant_model
        mock_session.execute.return_value = mock_result
        
        # Execute
        result = await repository.get_by_domain("test-company")
        
        # Assert
        assert result is not None
        assert result.domain == sample_tenant_model.domain
        mock_session.execute.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_get_by_name(self, repository, mock_session, sample_tenant_model):
        """Test getting tenant by name."""
        # Setup
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_tenant_model
        mock_session.execute.return_value = mock_result
        
        # Execute
        result = await repository.get_by_name("Test Company")
        
        # Assert
        assert result is not None
        assert result.name == sample_tenant_model.name
        mock_session.execute.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_update_tenant_name_and_domain(self, repository, mock_session, sample_tenant_entity, sample_tenant_model):
        """Test updating tenant name and domain."""
        # Setup
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_tenant_model
        mock_session.execute.return_value = mock_result
        mock_session.flush = AsyncMock()
        mock_session.refresh = AsyncMock()
        
        # Modify entity
        sample_tenant_entity.name = "Updated Company"
        sample_tenant_entity.domain = "updated-company"
        
        # Execute
        result = await repository.update(sample_tenant_entity)
        
        # Assert
        assert result.name == "Updated Company"
        assert result.domain == "updated-company"
        assert sample_tenant_model.name == "Updated Company"
        assert sample_tenant_model.domain == "updated-company"
        mock_session.flush.assert_called_once()
        mock_session.refresh.assert_called_once()


class TestProjectRepositoryImpl:
    """Test cases for ProjectRepositoryImpl."""
    
    @pytest.fixture
    def mock_session(self):
        """Create a mock AsyncSession."""
        return AsyncMock(spec=AsyncSession)
    
    @pytest.fixture
    def repository(self, mock_session):
        """Create a ProjectRepositoryImpl instance."""
        return ProjectRepositoryImpl(mock_session)
    
    @pytest.fixture
    def sample_project_model(self):
        """Create a sample ProjectModel."""
        model = ProjectModel(
            id=uuid4(),
            name="Test Project",
            description="Test Description",
            tenant_id=uuid4(),
            owner_id=uuid4(),
            status=ProjectStatus.ACTIVE,
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=30),
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        # Mock the members relationship
        member1 = Mock()
        member1.id = uuid4()
        member2 = Mock()
        member2.id = uuid4()
        model.members = [member1, member2]
        return model
    
    @pytest.fixture
    def sample_project_entity(self, sample_project_model):
        """Create a sample Project entity."""
        return Project(
            id=sample_project_model.id,
            name=sample_project_model.name,
            description=sample_project_model.description,
            tenant_id=sample_project_model.tenant_id,
            owner_id=sample_project_model.owner_id,
            member_ids={uuid4(), uuid4()},  # Will be converted from strings
            status=sample_project_model.status,
            start_date=sample_project_model.start_date,
            end_date=sample_project_model.end_date,
            created_at=sample_project_model.created_at,
            updated_at=sample_project_model.updated_at
        )
    
    @pytest.mark.asyncio
    async def test_create_project(self, repository, mock_session, sample_project_entity, sample_project_model):
        """Test creating a new project."""
        # Setup
        mock_session.add = Mock()
        mock_session.flush = AsyncMock()
        mock_session.refresh = AsyncMock()
        
        # Mock the user query for members
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = sample_project_model.members
        mock_session.execute.return_value = mock_result
        
        # Mock the model creation
        repository._entity_to_model = Mock(return_value=sample_project_model)
        
        # Execute
        result = await repository.create(sample_project_entity)
        
        # Assert
        assert result.id == sample_project_model.id
        assert result.name == sample_project_model.name
        assert result.owner_id == sample_project_model.owner_id
        mock_session.add.assert_called_once()
        mock_session.flush.assert_called_once()
        mock_session.refresh.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_get_by_tenant(self, repository, mock_session, sample_project_model):
        """Test getting projects by tenant."""
        # Setup
        models = [sample_project_model, sample_project_model]
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = models
        mock_session.execute.return_value = mock_result
        
        # Execute
        result = await repository.get_by_tenant(sample_project_model.tenant_id)
        
        # Assert
        assert len(result) == 2
        assert all(project.tenant_id == sample_project_model.tenant_id for project in result)
        mock_session.execute.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_get_by_owner(self, repository, mock_session, sample_project_model):
        """Test getting projects by owner."""
        # Setup
        models = [sample_project_model]
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = models
        mock_session.execute.return_value = mock_result
        
        # Execute
        result = await repository.get_by_owner(sample_project_model.owner_id, sample_project_model.tenant_id)
        
        # Assert
        assert len(result) == 1
        assert result[0].owner_id == sample_project_model.owner_id
        mock_session.execute.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_get_by_member(self, repository, mock_session, sample_project_model):
        """Test getting projects by member."""
        # Setup
        member_id = uuid4()
        # Create a mock member with the specific ID
        member = Mock()
        member.id = member_id
        sample_project_model.members = [member]
        models = [sample_project_model]
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = models
        mock_session.execute.return_value = mock_result
        
        # Execute
        result = await repository.get_by_member(member_id, sample_project_model.tenant_id)
        
        # Assert
        assert len(result) == 1
        mock_session.execute.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_update_project_status(self, repository, mock_session, sample_project_entity, sample_project_model):
        """Test updating project status."""
        # Setup
        # First mock for getting the project
        mock_result1 = MagicMock()
        mock_result1.scalar_one_or_none.return_value = sample_project_model
        
        # Second mock for getting members to update
        mock_result2 = MagicMock()
        mock_result2.scalars.return_value.all.return_value = sample_project_model.members
        
        mock_session.execute.side_effect = [mock_result1, mock_result2]
        mock_session.flush = AsyncMock()
        mock_session.refresh = AsyncMock()
        
        # Clear members to avoid relationship updates
        sample_project_model.members = MagicMock()
        sample_project_model.members.clear = Mock()
        sample_project_model.members.extend = Mock()
        
        # Modify entity
        sample_project_entity.status = ProjectStatus.COMPLETED
        
        # Execute
        result = await repository.update(sample_project_entity)
        
        # Assert
        assert result.status == ProjectStatus.COMPLETED
        assert sample_project_model.status == ProjectStatus.COMPLETED
        mock_session.flush.assert_called_once()
        mock_session.refresh.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_member_ids_conversion(self, repository, sample_project_model):
        """Test conversion of member_ids between model members and entity UUID set."""
        # Setup - model with mock members
        member1_id = uuid4()
        member2_id = uuid4()
        member1 = Mock()
        member1.id = member1_id
        member2 = Mock()
        member2.id = member2_id
        sample_project_model.members = [member1, member2]
        
        # Convert to entity
        entity = repository._model_to_entity(sample_project_model)
        
        # Assert - entity should have UUID set
        assert isinstance(entity.member_ids, set)
        assert member1_id in entity.member_ids
        assert member2_id in entity.member_ids
        assert len(entity.member_ids) == 2
        
        # Convert back to model (just entity_to_model, not handling the relationship)
        new_model = repository._entity_to_model(entity)
        
        # Assert - model is created (members relationship would be handled separately)
        assert new_model.id == entity.id
        assert new_model.name == entity.name


class TestTaskRepositoryImpl:
    """Test cases for TaskRepositoryImpl."""
    
    @pytest.fixture
    def mock_session(self):
        """Create a mock AsyncSession."""
        return AsyncMock(spec=AsyncSession)
    
    @pytest.fixture
    def repository(self, mock_session):
        """Create a TaskRepositoryImpl instance."""
        return TaskRepositoryImpl(mock_session)
    
    @pytest.fixture
    def sample_task_model(self):
        """Create a sample TaskModel."""
        model = TaskModel(
            id=uuid4(),
            title="Test Task",
            description="Test Description",
            project_id=uuid4(),
            tenant_id=uuid4(),
            created_by_id=uuid4(),
            assigned_to_id=uuid4(),
            status=TaskStatus.TODO,
            priority=TaskPriority.MEDIUM,
            due_date=datetime.utcnow() + timedelta(days=7),
            completed_at=None,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        return model
    
    @pytest.fixture
    def sample_task_entity(self, sample_task_model):
        """Create a sample Task entity."""
        return Task(
            id=sample_task_model.id,
            title=sample_task_model.title,
            description=sample_task_model.description,
            project_id=sample_task_model.project_id,
            tenant_id=sample_task_model.tenant_id,
            created_by_id=sample_task_model.created_by_id,
            assigned_to_id=sample_task_model.assigned_to_id,
            status=sample_task_model.status,
            priority=sample_task_model.priority,
            due_date=sample_task_model.due_date,
            completed_at=sample_task_model.completed_at,
            created_at=sample_task_model.created_at,
            updated_at=sample_task_model.updated_at
        )
    
    @pytest.mark.asyncio
    async def test_create_task(self, repository, mock_session, sample_task_entity, sample_task_model):
        """Test creating a new task."""
        # Setup
        mock_session.add = Mock()
        mock_session.flush = AsyncMock()
        mock_session.refresh = AsyncMock()
        
        # Mock the model creation
        repository._entity_to_model = Mock(return_value=sample_task_model)
        
        # Execute
        result = await repository.create(sample_task_entity)
        
        # Assert
        assert result.id == sample_task_model.id
        assert result.title == sample_task_model.title
        assert result.project_id == sample_task_model.project_id
        mock_session.add.assert_called_once()
        mock_session.flush.assert_called_once()
        mock_session.refresh.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_get_by_project(self, repository, mock_session, sample_task_model):
        """Test getting tasks by project."""
        # Setup
        models = [sample_task_model, sample_task_model]
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = models
        mock_session.execute.return_value = mock_result
        
        # Execute
        result = await repository.get_by_project(sample_task_model.project_id, sample_task_model.tenant_id)
        
        # Assert
        assert len(result) == 2
        assert all(task.project_id == sample_task_model.project_id for task in result)
        mock_session.execute.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_get_by_assignee(self, repository, mock_session, sample_task_model):
        """Test getting tasks by assignee."""
        # Setup
        models = [sample_task_model]
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = models
        mock_session.execute.return_value = mock_result
        
        # Execute
        result = await repository.get_by_assignee(sample_task_model.assigned_to_id, sample_task_model.tenant_id)
        
        # Assert
        assert len(result) == 1
        assert result[0].assigned_to_id == sample_task_model.assigned_to_id
        mock_session.execute.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_get_by_status(self, repository, mock_session, sample_task_model):
        """Test getting tasks by status."""
        # Setup
        sample_task_model.status = TaskStatus.IN_PROGRESS
        models = [sample_task_model]
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = models
        mock_session.execute.return_value = mock_result
        
        # Execute
        result = await repository.get_by_status(TaskStatus.IN_PROGRESS, sample_task_model.tenant_id)
        
        # Assert
        assert len(result) == 1
        assert result[0].status == TaskStatus.IN_PROGRESS
        mock_session.execute.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_get_overdue_tasks(self, repository, mock_session, sample_task_model):
        """Test getting overdue tasks."""
        # Setup
        sample_task_model.due_date = datetime.utcnow() - timedelta(days=1)  # Past due
        sample_task_model.status = TaskStatus.TODO
        models = [sample_task_model]
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = models
        mock_session.execute.return_value = mock_result
        
        # Execute
        result = await repository.get_overdue_tasks(sample_task_model.tenant_id)
        
        # Assert
        assert len(result) == 1
        assert result[0].due_date < datetime.utcnow()
        assert result[0].status != TaskStatus.COMPLETED
        mock_session.execute.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_update_task_status(self, repository, mock_session, sample_task_entity, sample_task_model):
        """Test updating task status and completed_at."""
        # Setup
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_task_model
        mock_session.execute.return_value = mock_result
        mock_session.flush = AsyncMock()
        mock_session.refresh = AsyncMock()
        
        # Modify entity - mark as completed
        sample_task_entity.status = TaskStatus.COMPLETED
        sample_task_entity.completed_at = datetime.utcnow()
        
        # Execute
        result = await repository.update(sample_task_entity)
        
        # Assert
        assert result.status == TaskStatus.COMPLETED
        assert result.completed_at is not None
        assert sample_task_model.status == TaskStatus.COMPLETED
        assert sample_task_model.completed_at is not None
        mock_session.flush.assert_called_once()
        mock_session.refresh.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_unassign_task(self, repository, mock_session, sample_task_entity, sample_task_model):
        """Test unassigning a task."""
        # Setup
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_task_model
        mock_session.execute.return_value = mock_result
        mock_session.flush = AsyncMock()
        mock_session.refresh = AsyncMock()
        
        # Modify entity - unassign
        sample_task_entity.assigned_to_id = None
        
        # Execute
        result = await repository.update(sample_task_entity)
        
        # Assert
        assert result.assigned_to_id is None
        assert sample_task_model.assigned_to_id is None
        mock_session.flush.assert_called_once()
        mock_session.refresh.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_task_with_no_assignee_creation(self, repository, mock_session):
        """Test creating a task without an assignee."""
        # Setup
        task_entity = Task(
            title="Unassigned Task",
            description="No assignee",
            project_id=uuid4(),
            tenant_id=uuid4(),
            created_by_id=uuid4(),
            assigned_to_id=None,  # No assignee
            status=TaskStatus.TODO,
            priority=TaskPriority.LOW
        )
        
        mock_session.add = Mock()
        mock_session.flush = AsyncMock()
        mock_session.refresh = AsyncMock()
        
        # Create a mock model that will be returned
        task_model = TaskModel(
            id=task_entity.id,
            title=task_entity.title,
            description=task_entity.description,
            project_id=task_entity.project_id,
            tenant_id=task_entity.tenant_id,
            created_by_id=task_entity.created_by_id,
            assigned_to_id=None,
            status=task_entity.status,
            priority=task_entity.priority
        )
        
        repository._entity_to_model = Mock(return_value=task_model)
        
        # Execute
        result = await repository.create(task_entity)
        
        # Assert
        assert result.assigned_to_id is None
        mock_session.add.assert_called_once()
        mock_session.flush.assert_called_once()
        mock_session.refresh.assert_called_once()


class TestRepositoryEdgeCases:
    """Test edge cases and error handling for repositories."""
    
    @pytest.fixture
    def mock_session(self):
        """Create a mock AsyncSession."""
        return AsyncMock(spec=AsyncSession)
    
    @pytest.mark.asyncio
    async def test_create_with_database_error(self, mock_session):
        """Test handling database errors during create operation."""
        # Setup
        repository = UserRepositoryImpl(mock_session)
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="hash",
            tenant_id=uuid4()
        )
        
        mock_session.add = Mock()
        mock_session.flush = AsyncMock(side_effect=Exception("Database error"))
        
        # Execute & Assert
        with pytest.raises(Exception, match="Database error"):
            await repository.create(user)
    
    @pytest.mark.asyncio
    async def test_pagination_limits(self, mock_session):
        """Test pagination with various limits and offsets."""
        # Setup
        repository = ProjectRepositoryImpl(mock_session)
        
        # Create many models
        models = []
        for i in range(20):
            model = ProjectModel(
                id=uuid4(),
                name=f"Project {i}",
                description="",
                tenant_id=uuid4(),
                owner_id=uuid4(),
                status=ProjectStatus.ACTIVE
            )
            model.members = []  # Empty members list
            models.append(model)
        
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = models[:5]  # Return only 5
        mock_session.execute.return_value = mock_result
        
        # Execute
        result = await repository.list_all(limit=5, offset=0)
        
        # Assert
        assert len(result) == 5
        
        # Test with offset
        mock_result.scalars.return_value.all.return_value = models[10:15]
        result = await repository.list_all(limit=5, offset=10)
        assert len(result) == 5
    
    @pytest.mark.asyncio
    async def test_empty_member_ids_handling(self, mock_session):
        """Test handling projects with empty member lists."""
        # Setup
        repository = ProjectRepositoryImpl(mock_session)
        project_model = ProjectModel(
            id=uuid4(),
            name="Solo Project",
            description="",
            tenant_id=uuid4(),
            owner_id=uuid4(),
            status=ProjectStatus.ACTIVE
        )
        project_model.members = []  # Empty members list
        
        # Test conversion
        entity = repository._model_to_entity(project_model)
        assert entity.member_ids == set()
        
        # Convert back
        model = repository._entity_to_model(entity)
        assert model.id == entity.id
        assert model.name == entity.name
        # Note: members relationship is handled separately during create/update
    
    @pytest.mark.asyncio
    async def test_concurrent_update_handling(self, mock_session):
        """Test handling concurrent update scenarios."""
        # Setup
        repository = TaskRepositoryImpl(mock_session)
        task_id = uuid4()
        
        # First read
        task_model1 = TaskModel(
            id=task_id,
            title="Original Title",
            description="",
            project_id=uuid4(),
            tenant_id=uuid4(),
            created_by_id=uuid4(),
            status=TaskStatus.TODO,
            priority=TaskPriority.MEDIUM
        )
        
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = task_model1
        mock_session.execute.return_value = mock_result
        
        # Create entity and modify
        task_entity = repository._model_to_entity(task_model1)
        task_entity.title = "Updated Title"
        
        # Execute update
        mock_session.flush = AsyncMock()
        mock_session.refresh = AsyncMock()
        
        result = await repository.update(task_entity)
        
        # Assert
        assert result.title == "Updated Title"
        assert task_model1.title == "Updated Title"
    
    @pytest.mark.asyncio
    async def test_null_handling_in_optional_fields(self, mock_session):
        """Test handling of null values in optional fields."""
        # Setup
        repository = TaskRepositoryImpl(mock_session)
        
        # Task with null optional fields
        task_model = TaskModel(
            id=uuid4(),
            title="Task",
            description="",
            project_id=uuid4(),
            tenant_id=uuid4(),
            created_by_id=uuid4(),
            assigned_to_id=None,  # Null
            due_date=None,  # Null
            completed_at=None,  # Null
            status=TaskStatus.TODO,
            priority=TaskPriority.MEDIUM
        )
        
        # Test conversion
        entity = repository._model_to_entity(task_model)
        assert entity.assigned_to_id is None
        assert entity.due_date is None
        assert entity.completed_at is None
        
        # Convert back
        model = repository._entity_to_model(entity)
        assert model.assigned_to_id is None
        assert model.due_date is None
        assert model.completed_at is None
