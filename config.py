"""
Application configuration module.
"""

import os
from typing import List, Union
from pydantic import field_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings."""
    
    # Database Configuration
    database_url: str = "postgresql+asyncpg://pm_user:pm_password@localhost:5432/project_management"
    test_database_url: str = "postgresql+asyncpg://pm_user:pm_password@localhost:5432/project_management_test"
    
    # JWT Configuration
    secret_key: str = "development-secret-key-change-this-in-production-minimum-32-characters"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    
    # Application Configuration
    debug: bool = True
    api_v1_str: str = "/api/v1"
    project_name: str = "Project Management API"
    
    # CORS Configuration
    backend_cors_origins: str = "http://localhost:3000,http://localhost:8080,http://localhost:8081,http://127.0.0.1:3000,http://127.0.0.1:8080"
    
    @property
    def cors_origins_list(self) -> List[str]:
        """Parse CORS origins string into list."""
        if isinstance(self.backend_cors_origins, str):
            return [origin.strip() for origin in self.backend_cors_origins.split(',') if origin.strip()]
        return []
    
    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()