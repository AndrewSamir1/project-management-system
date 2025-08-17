# Multi-Tenant Project Management API

A comprehensive backend implementation showcasing **Clean Architecture** principles with FastAPI, SQLAlchemy 2.0, and PostgreSQL.

## 🎯 What This Demonstrates

### Clean Architecture Implementation

- ✅ **4-Layer Separation**: Domain, Application, Infrastructure, API
- ✅ **Dependency Inversion**: High-level modules independent of frameworks
- ✅ **Repository Pattern**: Abstract interfaces with concrete implementations
- ✅ **Use Case Pattern**: Business logic encapsulation
- ✅ **Domain Entities**: Rich business objects with validation

### Multi-Tenancy Excellence

- ✅ **Complete Data Isolation**: Every entity includes tenant_id
- ✅ **Security**: JWT tokens with tenant context
- ✅ **Database Constraints**: Foreign keys ensure data integrity
- ✅ **Query Filtering**: All operations respect tenant boundaries

### Modern Technical Practices

- ✅ **Python 3.11+**: Latest async/await patterns
- ✅ **SQLAlchemy 2.0**: Async database operations
- ✅ **Type Safety**: Full type hints throughout
- ✅ **Auto-Documentation**: OpenAPI/Swagger generation

## 🏗️ Architecture Overview

```
backend/
├── domain/           # Business entities and rules
│   ├── entities/    # User, Tenant, Project, Task
│   ├── exceptions/  # Domain-specific errors
│   └── repositories/ # Abstract interfaces
├── application/     # Use cases and business logic
│   ├── interfaces/  # Service contracts
│   └── use_cases/   # Auth, Project, Task operations
├── infrastructure/ # External concerns
│   ├── database/   # SQLAlchemy models
│   ├── auth/       # JWT, password services
│   └── repositories/ # Concrete implementations
└── api/            # FastAPI application
    ├── endpoints/  # REST endpoints
    ├── schemas/    # Pydantic models
    └── dependencies/ # DI and middleware
```

## 🚀 Quick Start

### Prerequisites

- Docker & Docker Compose
- That's it! 🐳

### 1. Setup & Run

```bash
# Start all services (builds automatically)
docker-compose up --build -d
```

### 2. Access the Application

- **📖 API Documentation**: http://localhost:8000/api/v1/docs
- **🌐 Health Check**: http://localhost:8000/health

## 🗄️ Database Schema

### Core Tables

```sql
tenants     (id, name, domain, created_at, ...)
users       (id, email, username, tenant_id, role, ...)
projects    (id, name, description, tenant_id, owner_id, ...)
tasks       (id, title, description, project_id, tenant_id, ...)
project_members (project_id, user_id)  -- Many-to-many
```

### Key Relationships

- **Users** belong to **Tenants** (many-to-one)
- **Projects** belong to **Tenants** and have **owners** (many-to-one)
- **Tasks** belong to **Projects** and **Tenants** (many-to-one)
- **Projects** have many **members** (many-to-many)

## 🔒 Security Features

### Multi-Tenant Isolation

- Every database query filters by `tenant_id`
- JWT tokens contain tenant context
- API endpoints validate tenant access
- Foreign key constraints ensure referential integrity

### Role-Based Access

- **Admin**: Full tenant management
- **Manager**: Project creation and management
- **Member**: Task participation

## 📚 Core API Endpoints

### Authentication

- `POST /api/v1/auth/register` - User registration with tenant creation
- `POST /api/v1/auth/login` - User authentication

### Projects

- `GET /api/v1/projects/` - List user's projects
- `POST /api/v1/projects/` - Create new project (Manager/Admin only)
- `GET /api/v1/projects/{id}` - Get specific project
- `PUT /api/v1/projects/{id}` - Update project
- `DELETE /api/v1/projects/{id}` - Delete project

### Tasks

- `GET /api/v1/tasks/` - List tasks (with filters)
- `POST /api/v1/tasks/` - Create new task
- `GET /api/v1/tasks/{id}` - Get specific task
- `PUT /api/v1/tasks/{id}` - Update task
- `DELETE /api/v1/tasks/{id}` - Delete task

## 🛠️ Development Commands

```bash
docker-compose up --build -d              # Start development environment
docker-compose down                        # Stop all services
docker-compose logs -f                     # View all logs
docker-compose logs -f api                 # View API logs only
docker-compose exec api bash               # Access API container
docker-compose exec postgres bash          # Access database container
docker-compose exec api pytest             # Run tests
docker system prune                        # Clean up Docker resources
```

## 🧪 Testing

```bash
# Run unit tests
docker-compose exec api pytest

# Test specific components
docker-compose exec api pytest tests/test_domain_entities.py
```

### Migrations

```bash
# Run migrations
docker-compose exec api alembic upgrade head

# Create new migration
docker-compose exec api alembic revision --autogenerate -m "Description"
```

## 🎯 Key Features Demonstrated

### 1. Tenant Isolation

- Complete data separation between organizations
- Automatic tenant filtering in all queries
- Secure multi-tenant JWT authentication

### 2. Clean Architecture

- Domain logic independent of frameworks
- Testable business entities
- Clear dependency direction (inward only)
- Easy to swap infrastructure components

### 3. Modern Development

- Async/await throughout the stack
- Type safety with Python type hints
- Automatic API documentation
- Database migrations with Alembic

### 4. Business Logic

- Rich domain entities with validation
- Use cases encapsulate business workflows
- Proper error handling and user feedback
- Role-based authorization

## 📊 Manual Setup (Alternative)

If you prefer not to use Docker:

### 1. Requirements

- Python 3.11+
- PostgreSQL 16+

### 2. Environment Setup

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows

# Install dependencies
pip install -r requirements.txt

# Create .env file
cat > .env << EOF
DATABASE_URL=postgresql+asyncpg://username:password@localhost:5432/project_management
SECRET_KEY=your-super-secret-key-change-this-in-production-minimum-32-characters
DEBUG=True
EOF

# Setup database
createdb project_management
alembic upgrade head

# Start server
python main.py
```

## 🐛 Troubleshooting

### Common Issues

**Port conflicts**: Change ports in `docker-compose.yml` if needed

```bash
# Check what's using ports
lsof -i :8000  # API
lsof -i :5432  # Database
```

**Container won't start**: Check logs and rebuild

```bash
docker-compose logs -f api
docker-compose build --no-cache
```

**Database connection issues**: Verify PostgreSQL container

```bash
docker-compose logs -f postgres
docker-compose restart postgres
```

## 🏆 Interview Success Metrics

This project demonstrates:

- ✅ **Senior-level architecture** understanding
- ✅ **Clean code** principles and practices
- ✅ **Security-first** approach to multi-tenancy
- ✅ **Modern Python** development skills
- ✅ **Database design** expertise
- ✅ **API development** best practices
- ✅ **Testing** mindset and structure

---

The implementation prioritizes **code quality**, **architectural excellence**, and **security** - exactly what senior developers should demonstrate.

**Ready to showcase Clean Architecture and multi-tenant development expertise!** 🚀
