"""Integration tests for the application."""

import pytest
import asyncio
from httpx import AsyncClient
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from datetime import datetime

from main import app
from infrastructure.database.base import Base
from api.dependencies.database import get_session
from config import settings

# Use PostgreSQL for testing instead of SQLite
TEST_DATABASE_URL = "postgresql+asyncpg://pm_user:pm_password@test_db:5432/project_management_test"

# Create a module-level engine
_engine = None
_session_factory = None


@pytest.fixture
async def test_app(request):
    """Create test application."""
    # Use the global session factory
    global _session_factory
    
    # Override database dependency
    async def override_get_session():
        # Use the session factory
        async with _session_factory() as session:
            yield session
    
    # Store original overrides
    original_overrides = app.dependency_overrides.copy()
    
    # Set new overrides
    app.dependency_overrides[get_session] = override_get_session
    
    # Add finalizer to restore original overrides
    def cleanup():
        app.dependency_overrides = original_overrides
    
    request.addfinalizer(cleanup)
    
    return app


@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for pytest-asyncio."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
async def db_engine(request):
    """Create database engine."""
    global _engine
    
    if _engine is None:
        _engine = create_async_engine(TEST_DATABASE_URL, echo=False)
        
        # Create tables
        async with _engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        
        # Add finalizer to drop tables
        async def cleanup():
            async with _engine.begin() as conn:
                await conn.run_sync(Base.metadata.drop_all)
        
        request.addfinalizer(lambda: asyncio.get_event_loop().run_until_complete(cleanup()))
    
    return _engine


@pytest.fixture
async def async_session(db_engine):
    """Create database session."""
    global _session_factory
    
    if _session_factory is None:
        # Create session factory
        _session_factory = sessionmaker(
            db_engine, class_=AsyncSession, expire_on_commit=False
        )
    
    return _session_factory


@pytest.fixture
def client():
    """Create test client."""
    # Use the app directly without async
    return AsyncClient(app=app, base_url="http://test")


@pytest.mark.asyncio
async def test_register_login_flow(client):
    """Test complete user registration and login flow."""
    # Use timestamp to create unique email
    timestamp = int(datetime.now().timestamp())
    
    # Step 1: Register a new user and tenant
    register_data = {
        "email": f"integration_{timestamp}@example.com",
        "username": f"integration_user_{timestamp}",
        "password": "secure_password",
        "first_name": "Integration",
        "last_name": "Test",
        "tenant_name": "Integration Tenant",
        "tenant_domain": f"integration_{timestamp}"
    }
    
    register_response = await client.post("/api/v1/auth/register", json=register_data)
    
    assert register_response.status_code == 200
    register_result = register_response.json()
    assert register_result["access_token"] is not None
    assert register_result["user"]["email"] == register_data["email"]
    
    # Save token for authentication
    access_token = register_result["access_token"]
    headers = {"Authorization": f"Bearer {access_token}"}
    
    # Step 2: Login with the created user
    login_data = {
        "email": register_data["email"],
        "password": register_data["password"]
    }
    
    login_response = await client.post("/api/v1/auth/login", json=login_data)
    
    assert login_response.status_code == 200
    login_result = login_response.json()
    assert login_result["access_token"] is not None
    assert login_result["user"]["email"] == register_data["email"]


@pytest.mark.asyncio
async def test_project_task_flow(client):
    """Test complete project and task flow."""
    # Use timestamp to create unique email
    timestamp = int(datetime.now().timestamp())
    
    # Step 1: Register a new user for this test
    register_data = {
        "email": f"project_test_{timestamp}@example.com",
        "username": f"project_user_{timestamp}",
        "password": "secure_password",
        "first_name": "Project",
        "last_name": "Test",
        "tenant_name": "Project Tenant",
        "tenant_domain": f"project_{timestamp}"
    }
    
    register_response = await client.post("/api/v1/auth/register", json=register_data)
    assert register_response.status_code == 200
    
    # Save token for authentication
    access_token = register_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {access_token}"}
    
    # Step 2: Create a new project
    project_data = {
        "name": "Integration Project",
        "description": "Project for integration testing",
        "start_date": datetime.now().isoformat(),
        "end_date": None
    }
    
    project_response = await client.post(
        "/api/v1/projects/", 
        json=project_data,
        headers=headers
    )
    
    # Print response body if status code is not 200
    if project_response.status_code != 200:
        print(f"Project creation error: {project_response.status_code}")
        print(f"Response body: {project_response.text}")
        
    assert project_response.status_code == 200
    project_result = project_response.json()
    assert project_result["name"] == project_data["name"]
    assert project_result["description"] == project_data["description"]
    
    # Save project ID
    project_id = project_result["id"]
    
    # Step 3: Get the created project
    get_project_response = await client.get(
        f"/api/v1/projects/{project_id}",
        headers=headers
    )
    
    assert get_project_response.status_code == 200
    get_project_result = get_project_response.json()
    assert get_project_result["id"] == project_id
    assert get_project_result["name"] == project_data["name"]
    
    # Step 4: Create a task for the project
    task_data = {
        "title": "Integration Task",
        "description": "Task for integration testing",
        "priority": "high",
        "due_date": None
    }
    
    # Add project_id to the task data
    task_data["project_id"] = project_id
    
    task_response = await client.post(
        "/api/v1/tasks/",
        json=task_data,
        headers=headers
    )
    
    assert task_response.status_code == 200
    task_result = task_response.json()
    assert task_result["title"] == task_data["title"]
    assert task_result["description"] == task_data["description"]
    assert task_result["project_id"] == project_id
    
    # Save task ID
    task_id = task_result["id"]
    
    # Step 5: Get the created task
    get_task_response = await client.get(
        f"/api/v1/tasks/{task_id}",
        headers=headers
    )
    
    assert get_task_response.status_code == 200
    get_task_result = get_task_response.json()
    assert get_task_result["id"] == task_id
    assert get_task_result["title"] == task_data["title"]
    
    # Step 6: Update the task
    update_task_data = {
        "title": "Updated Task",
        "description": "Updated description",
        "status": "in_progress"
    }
    
    update_task_response = await client.put(
        f"/api/v1/tasks/{task_id}",
        json=update_task_data,
        headers=headers
    )
    
    assert update_task_response.status_code == 200
    update_task_result = update_task_response.json()
    assert update_task_result["title"] == update_task_data["title"]
    assert update_task_result["description"] == update_task_data["description"]
    assert update_task_result["status"] == update_task_data["status"]
    
    # Step 7: List all tasks for the project
    list_tasks_response = await client.get(
        f"/api/v1/tasks/?project_id={project_id}",
        headers=headers
    )
    
    assert list_tasks_response.status_code == 200
    list_tasks_result = list_tasks_response.json()
    assert "tasks" in list_tasks_result
    assert isinstance(list_tasks_result["tasks"], list)
    assert len(list_tasks_result["tasks"]) == 1
    assert list_tasks_result["tasks"][0]["id"] == task_id
    
    # Step 8: Delete the task
    delete_task_response = await client.delete(
        f"/api/v1/tasks/{task_id}",
        headers=headers
    )
    
    assert delete_task_response.status_code == 200
    
    # Verify task is deleted
    get_deleted_task_response = await client.get(
        f"/api/v1/tasks/{task_id}",
        headers=headers
    )
    
    assert get_deleted_task_response.status_code == 404