"""API v1 router configuration."""

from fastapi import APIRouter

from .endpoints.auth import router as auth_router
from .endpoints.projects import router as projects_router
from .endpoints.tasks import router as tasks_router

api_v1_router = APIRouter()

# Include all endpoint routers
api_v1_router.include_router(auth_router)
api_v1_router.include_router(projects_router)
api_v1_router.include_router(tasks_router)